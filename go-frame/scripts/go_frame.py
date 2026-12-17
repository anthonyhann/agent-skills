#!/usr/bin/env python3
"""Read-only planning and confirmed, shadow-first goctl generation (stdlib only)."""
import argparse
import hashlib
import hmac
import html
import unicodedata
from urllib.parse import unquote, urlsplit
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

SKILL = Path(__file__).resolve().parents[1] / "SKILL.md"
KINDS = ("api", "rpc", "model-ddl", "model-datasource")
STATUSES = {"PASS", "WARN", "FAIL", "BLOCKED", "SKIP"}

class Blocked(Exception):
    pass

class Failed(Exception):
    pass

class JsonParser(argparse.ArgumentParser):
    def error(self, message):
        raise Blocked("invalid command arguments; use --help for interface")

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()

def policy():
    text = SKILL.read_text(encoding="utf-8")
    marker = re.search(r"<!--\s*go-frame-policy\s*-->", text)
    match = re.search(r"```json\s*\n(.*?)\n```", text[marker.end():], re.S) if marker else None
    if not match:
        raise Blocked("missing machine policy in SKILL.md")
    p = json.loads(match[1])
    fields = {"schema_version", "goctl_version", "style", "template_archive",
              "template_groups", "cache_key_max_bytes", "cache_value_max_bytes"}
    if not isinstance(p, dict) or set(p) != fields:
        raise Blocked("invalid policy fields")
    if type(p["schema_version"]) is not int or p["schema_version"] != 1:
        raise Blocked("unsupported policy schema")
    for key in ("cache_key_max_bytes", "cache_value_max_bytes"):
        if type(p[key]) is not int or p[key] <= 0:
            raise Blocked("invalid policy limits")
    if not isinstance(p["goctl_version"], str) or not re.fullmatch(r"\d+\.\d+\.\d+", p["goctl_version"]):
        raise Blocked("invalid policy version")
    if not isinstance(p["style"], str) or not re.fullmatch(r"[a-z][a-z0-9_]*", p["style"]):
        raise Blocked("invalid policy style")
    safe_relative(p["template_archive"])
    groups = p["template_groups"]
    if not isinstance(groups, list) or not groups or any(not isinstance(g, str) for g in groups) or len(set(groups)) != len(groups):
        raise Blocked("invalid template groups")
    if any(not isinstance(g, str) or not re.fullmatch(r"[a-z]+", g) for g in groups):
        raise Blocked("invalid template group")
    return p

def safe_relative(value):
    if not isinstance(value, str) or not value or "\\" in value:
        raise Blocked("invalid relative path")
    p = PurePosixPath(value)
    if p.is_absolute() or ".." in p.parts or value != p.as_posix():
        raise Blocked("unsafe relative path")
    return value

def inside(root, value):
    path = Path(value)
    path = path if path.is_absolute() else root / path
    try:
        rel = path.absolute().relative_to(root)
    except ValueError:
        raise Blocked("path outside project") from None
    for parent in (root, *[root / Path(*rel.parts[:i]) for i in range(1, len(rel.parts) + 1)]):
        if parent.is_symlink():
            raise Blocked("symlinks are not supported")
    safe_relative(rel.as_posix())
    return path

def snapshot(root):
    result = {}
    if not root.is_dir() or root.is_symlink():
        raise Blocked("project must be an existing non-symlink directory")
    for base, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        for name in dirs + sorted(files):
            path = Path(base) / name
            if path.is_symlink():
                raise Blocked("project contains symlink; refusing unsafe snapshot")
            if path.is_dir():
                continue
            if not path.is_file():
                raise Blocked("project contains non-regular file")
            rel = path.relative_to(root).as_posix()
            result[rel] = {"sha256": digest(path.read_bytes()), "mode": path.stat().st_mode & 0o777}
    return result

def environment(offline=True):
    env = os.environ.copy()
    env["GOTOOLCHAIN"] = "local"
    if offline:
        env.update(GOPROXY="off", GOSUMDB="off", GOFLAGS="-mod=readonly", GOWORK="off")
    return env

def run(argv, cwd, env=None, secret=None):
    try:
        result = subprocess.run([str(a) for a in argv], cwd=cwd,
                                env=env or environment(), shell=False, timeout=120,
                                capture_output=True, text=True)
    except (OSError, subprocess.TimeoutExpired):
        raise Blocked("tool unavailable or timed out (output suppressed)") from None
    if result.returncode:
        # Never replay subprocess output: tools may echo credentials or private data.
        raise Failed("tool command failed (output suppressed)")
    return result.stdout

def binary(name):
    found = shutil.which(str(name))
    if not found:
        raise Blocked("required tool unavailable: " + str(name))
    p = Path(found).resolve()
    return {"path": str(p), "sha256": digest(p.read_bytes())}

def number(value):
    parts = tuple(int(n) for n in value.split("."))
    return parts + (0,) * (3 - len(parts))

def templates(p, home):
    archive = inside(SKILL.parent.resolve(), p["template_archive"])
    expected = {}
    with tarfile.open(archive, "r:gz") as tar:
        names = {m.name.rstrip("/") for m in tar.getmembers()}
        for member in tar.getmembers():
            safe_relative(member.name.rstrip("/"))
            parts = PurePosixPath(member.name).parts
            if parts and parts[-1].startswith("._") and member.isfile():
                counterpart = PurePosixPath(*parts[:-1], parts[-1][2:]).as_posix()
                if counterpart in names and tar.extractfile(member).read(4) == b"\x00\x05\x16\x07":
                    continue  # Verified macOS AppleDouble metadata, not an effective template.
                raise Blocked("invalid archive metadata")
            if not parts or parts[0] != p["goctl_version"]:
                raise Blocked("unexpected archive root")
            if member.isdir():
                continue
            if not member.isfile() or len(parts) < 3 or parts[1] not in p["template_groups"]:
                raise Blocked("unsafe or unexpected archive member")
            rel = PurePosixPath(*parts[1:]).as_posix()
            if rel in expected:
                raise Blocked("duplicate archive member")
            expected[rel] = digest(tar.extractfile(member).read())
    if {name.split("/")[0] for name in expected} != set(p["template_groups"]):
        raise Blocked("archive missing template groups")
    actual = snapshot(home)
    if {k: v["sha256"] for k, v in actual.items()} != expected:
        raise Blocked("effective templates differ from complete archive")
    if "model" in p["template_groups"]:
        content = b"\n".join((home / n).read_bytes() for n in expected if n.startswith("model/"))
        if not model_fingerprint(content):
            raise Blocked("model templates lack go-lib fingerprint")
    return {"path": str(home), "archive_sha256": digest(archive.read_bytes()), "files": actual}

def spec_inputs(root, spec, kind):
    visited = set()
    def visit(path):
        path = inside(root, path)
        if not path.is_file():
            raise Blocked("spec/import missing")
        rel = path.relative_to(root).as_posix()
        if rel in visited:
            return
        visited.add(rel)
        text = path.read_text(encoding="utf-8")
        imports = re.findall(r'\bimport\s+(?:public\s+|weak\s+)?"([^"]+)"', text)
        imports += re.findall(r'"([^"]+)"', "\n".join(re.findall(r'\bimport\s*\((.*?)\)', text, re.S)))
        for name in imports:
            safe_relative(name)
            candidate = path.parent / name
            if kind == "rpc" and not candidate.exists():
                candidate = root / name
            if kind == "rpc" and name.startswith("google/protobuf/") and not candidate.exists():
                raise Blocked("vendor protobuf imports into project for reproducible generation")
            visit(candidate)
    visit(spec)
    return sorted(visited)

def preflight(args, p):
    root = Path(args.project).absolute()
    if root.resolve() != root:
        raise Blocked("project path must not traverse symlinks")
    files = snapshot(root)
    tools = {"goctl": binary(args.goctl or "goctl"), "go": binary("go")}
    try:
        version = run([tools["goctl"]["path"], "--version"], root)
        go = run([tools["go"]["path"], "version"], root)
    except Failed:
        raise Blocked("cannot inspect local tool versions") from None
    if not re.search(r"(?<![\d.])" + re.escape(p["goctl_version"]) + r"(?![\d.])", version):
        raise Blocked("goctl version mismatch")
    match = re.search(r"\bgo(\d+\.\d+(?:\.\d+)?)\b", go)
    if not match:
        raise Blocked("cannot determine local Go version")
    gomod = root / "go.mod"
    if gomod.exists():
        text = gomod.read_text()
        requirements = re.findall(r"^(?:go|toolchain)\s+(?:go)?(\d+\.\d+(?:\.\d+)?)\s*$", text, re.M)
        if not requirements or any(number(v) > number(match[1]) for v in requirements):
            raise Blocked("local Go is older than go/toolchain requirement")
    home = Path(args.template_home or (Path.home() / ".goctl" / p["goctl_version"])).absolute()
    if home.resolve() != home:
        raise Blocked("template path traverses symlink")
    template = templates(p, home)
    if args.kind == "rpc":
        for name in ("protoc", "protoc-gen-go", "protoc-gen-go-grpc"):
            tools[name] = binary(name)
        for name, flag in (("protoc", "--version"), ("protoc-gen-go", "--version"), ("protoc-gen-go-grpc", "--version")):
            try:
                run([tools[name]["path"], flag], root)
            except Failed:
                raise Blocked("cannot inspect RPC tool version") from None
    if args.kind.startswith("model") and "model" not in p["template_groups"]:
        raise Blocked("model requires bound go-lib templates; version alone is insufficient")
    inputs = spec_inputs(root, args.spec, args.kind) if args.spec else []
    runtime_path = os.pathsep.join(dict.fromkeys(
        [str(Path(t["path"]).parent) for t in tools.values()] + os.environ.get("PATH", os.defpath).split(os.pathsep)))
    return {"project": str(root), "kind": args.kind, "tools": tools, "runtime_path": runtime_path,
            "module_state": "present" if gomod.exists() else "missing: plan requires explicit --module",
            "template": template, "target": files, "inputs": inputs, "policy": p}

def protected(name):
    parts = PurePosixPath(name).parts
    return (bool(set(parts[:-1]) & {"logic", "svc", "config", "middleware"})
            or parts[-1] == "main.go" or (len(parts) == 1 and name.endswith(".go"))
            or (name.endswith("_model.go") and not name.endswith("_model_gen.go")))

def owned(name, content):
    if protected(name) or not name.endswith(".go"):
        return False
    # Only a canonical generator header before the package is provenance. A
    # familiar filename, stray DO NOT EDIT, or marker in a body is not evidence.
    header = content[:4096].split(b"\npackage ", 1)[0]
    return bool(re.search(
        rb"\A(?://[^\n]*\n|\s)*?// Code generated by "
        rb"(?:goctl|protoc-gen-go|protoc-gen-go-grpc)\. DO NOT EDIT\.\r?$",
        header, re.M))

def model_fingerprint(content):
    # Ignore comments (but not string literals); words in a comment cannot make
    # stock sqlc output appear to implement the go-lib contract.
    code = re.sub(rb'"(?:\\.|[^"\\])*"|`[^`]*`|//[^\n]*|/\*.*?\*/',
                  lambda m: b"" if m[0].startswith((b"//", b"/*")) else m[0],
                  content, flags=re.S)
    return (b'"github.com/your-org/go-libs/go-lib/model"' in code
            and bool(re.search(rb"\*model\.BaseModel\b", code))
            and bool(re.search(rb"\bmodel\.IBaseModel\b", code))
            and bool(re.search(rb"\bmodel\.NewBaseModel\s*\(", code)))

def plan(args, p):
    data = preflight(args, p)
    root = Path(data["project"])
    if not args.spec:
        raise Blocked("plan requires spec (datasource uses an explicit local scope file)")
    output = args.output or ("model" if args.kind.startswith("model") else ".")
    output = inside(root, output).relative_to(root).as_posix()
    if ".git" in PurePosixPath(output).parts:
        raise Blocked("output must not use git metadata")
    module = args.module
    if "go.mod" not in data["target"]:
        if not module or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", module) or ".." in module:
            raise Blocked("missing go.mod: explicit valid --module required")
    elif module:
        raise Blocked("--module only allowed without go.mod")
    data.update(schema_version=1, spec=inside(root, args.spec).relative_to(root).as_posix(),
                output=output, module=module)
    data["paths"] = {name: {"status": "protected" if not owned(name, (root / name).read_bytes()) else "owned",
                            **fp} for name, fp in data["target"].items()}
    if args.kind == "model-datasource":
        if not args.remote_approved or not args.db_env or not args.tables or not args.dsn_env:
            raise Blocked("datasource blocked: explicit tables, dsn-env, db-env and remote approval required")
        if not re.fullmatch(r"[A-Za-z0-9_$]+(?:,[A-Za-z0-9_$]+)*", args.tables):
            raise Blocked("explicit table names only; no wildcards")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", args.dsn_env):
            raise Blocked("invalid DSN environment name")
        secret = os.environ.get(args.dsn_env)
        if not secret:
            raise Blocked("DSN environment variable missing")
        nonce = os.urandom(32).hex()
        data["datasource"] = {"tables": args.tables, "dsn_env": args.dsn_env, "db_env": args.db_env,
                              "nonce": nonce, "binding": hmac.new(bytes.fromhex(nonce), secret.encode(), "sha256").hexdigest()}
    data["commands"] = commands(data)
    if args.kind == "model-datasource" and secret in json.dumps(data, ensure_ascii=False):
        raise Blocked("DSN appears in project metadata; refusing unsafe plan")
    data["plan_id"] = digest(canonical(data))
    if args.plan_file:
        dest = Path(args.plan_file).absolute()
        if dest.exists() or dest.is_symlink() or dest.parent.resolve() != dest.parent:
            raise Blocked("plan file must be new, with a non-symlink parent")
        try:
            dest.relative_to(root)
        except ValueError:
            pass
        else:
            raise Blocked("plan file must be outside project to preserve target fingerprints")
        with dest.open("x", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2)
    return data

def revalidate(data, p):
    args = argparse.Namespace(project=data["project"], kind=data["kind"], spec=data["spec"],
                              template_home=data["template"]["path"], goctl=data["tools"]["goctl"]["path"])
    current = preflight(args, p)
    for key in ("project", "kind", "tools", "runtime_path", "module_state", "template", "target", "inputs", "policy"):
        if current[key] != data[key]:
            raise Blocked("plan drift: " + key)
    root = Path(data["project"])
    safe_relative(data["output"])
    if ".git" in PurePosixPath(data["output"]).parts:
        raise Blocked("output must not use git metadata")
    inside(root, data["output"])
    expected = {n: {"status": "owned" if owned(n, (root / n).read_bytes()) else "protected", **fp}
                for n, fp in current["target"].items()}
    if expected != data["paths"]:
        raise Blocked("ownership classification drift")
    if data["commands"] != commands(data):
        raise Blocked("command preview differs from fixed command builder")
    return root

def commands(data):
    tool = data["tools"]["goctl"]["path"]
    kind, spec, out = data["kind"], data["spec"], data["output"]
    common = ["--style", data["policy"]["style"], "--home", "<SHADOW_TEMPLATE_HOME>"]
    result = []
    if data["module"]:
        result.append({"stage": "module-init", "cwd": "<SHADOW_PROJECT>",
                       "argv": [data["tools"]["go"]["path"], "mod", "init", data["module"]]})
    if kind == "api":
        result.append({"stage": "validate", "cwd": "<SHADOW_PROJECT>",
                       "argv": [tool, "api", "validate", "--api", spec]})
        argv = [tool, "api", "go", "--api", spec, "--dir", out] + common
    elif kind == "rpc":
        argv = [tool, "rpc", "protoc", spec, "-I", ".", "-I", str(PurePosixPath(spec).parent),
                "--go_out=" + out, "--go-grpc_out=" + out, "--zrpc_out=" + out]
        for name in ("protoc-gen-go", "protoc-gen-go-grpc"):
            argv.append("--plugin=" + name + "=" + data["tools"][name]["path"])
        argv += common
    else:
        argv = [tool, "model", "mysql", "ddl" if kind == "model-ddl" else "datasource", "-c", "--dir", out]
        argv += ["--src", spec] if kind == "model-ddl" else ["--url", "<REDACTED_DSN>", "--table", data["datasource"]["tables"]]
        argv += common
    result.append({"stage": "generate", "cwd": "<SHADOW_PROJECT>", "argv": argv,
                   "dsn_binding": "plan.datasource.binding" if kind == "model-datasource" else None})
    return result

def api_tokens(content):
    # goctl formats the .api input as a side effect. Compare lexical tokens,
    # retaining quoted/raw literals and comments verbatim: whitespace inside a
    # tag or a string is contract data, not formatting.
    return [m[0] for m in re.finditer(
        rb'"(?:\\.|[^"\\])*"|`[^`]*`|//[^\r\n]*|/\*.*?\*/|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|[^\s]',
        content, re.S)]

def generate(data, shadow, home, secret):
    env = environment()
    env["HOME"] = str(home.parent)
    env["PATH"] = data["runtime_path"]
    env.pop("GOCTL_HOME", None)
    # goctl 1.10.1 treats nonempty GOWORK (including 'off') as a workspace
    # context and can incorrectly run mod init over an existing module. Use Go's
    # normal module discovery ONLY inside an isolated, workspace-free shadow.
    # Do not delete go.mod, rename the module, or rewrite generated imports.
    if any((parent / "go.work").exists() for parent in (shadow, *shadow.parents)):
        raise Blocked("shadow workspace discovery is not isolated")
    env.update(GOWORK="", GOENV="off", GO111MODULE="on")
    inside(shadow, data["output"]).mkdir(parents=True, exist_ok=True)
    module_files = {n: (shadow / n).read_bytes() for n in ("go.mod", "go.sum") if (shadow / n).is_file()}
    api_inputs = {n: (shadow / n).read_bytes() for n in data["inputs"]} if data["kind"] == "api" else {}
    for command in data["commands"]:
        argv = [str(home) if a == "<SHADOW_TEMPLATE_HOME>" else
                secret if a == "<REDACTED_DSN>" else a for a in command["argv"]]
        try:
            run(argv, shadow, env, secret)
        except Failed:
            raise Failed(command["stage"] + " command failed (output suppressed)") from None
        if command["stage"] == "module-init":
            module_files["go.mod"] = (shadow / "go.mod").read_bytes()
        elif any(not (shadow / n).is_file() or (shadow / n).read_bytes() != content
                 for n, content in module_files.items()):
            raise Failed("generator modified source/module inputs")
    for name, original in api_inputs.items():
        path = shadow / name
        if not path.is_file() or api_tokens(path.read_bytes()) != api_tokens(original):
            raise Failed("generator modified API contract tokens")
        # Proven formatting-only side effects are not merged into user inputs.
        path.write_bytes(original)
    if not (shadow / "go.mod").is_file():
        raise Failed("generator lost project module")
    # Nested module output would change import paths and must not be merged.
    if any(n.endswith("/go.mod") and n not in data["target"] for n in snapshot(shadow)):
        raise Failed("generator introduced a nested module")

def apply(args, p):
    data = json.loads(Path(args.plan).read_text())
    identity = data.pop("plan_id")
    if data.get("schema_version") != 1 or identity != digest(canonical(data)) or args.confirm != identity:
        raise Blocked("invalid plan or confirmation mismatch")
    data["plan_id"] = identity
    root = revalidate(data, p)
    secret = None
    if data["kind"] == "model-datasource":
        db = data["datasource"]
        if not args.allow_network or args.db_env != db["db_env"]:
            raise Blocked("datasource requires --allow-network and matching --db-env")
        if db["db_env"] == "prod" and args.confirm_prod != identity + ":prod":
            raise Blocked("production requires --confirm-prod PLAN_ID:prod")
        secret = os.environ.get(db["dsn_env"])
        binding = hmac.new(bytes.fromhex(db["nonce"]), (secret or "").encode(), "sha256").hexdigest()
        if not secret or not hmac.compare_digest(binding, db["binding"]):
            raise Blocked("datasource binding changed or missing")
    with tempfile.TemporaryDirectory(prefix="go-frame-") as work:
        shadow = Path(work) / "project"
        shutil.copytree(root, shadow, ignore=shutil.ignore_patterns(".git"))
        home = Path(work) / "home" / p["goctl_version"]
        shutil.copytree(data["template"]["path"], home)
        generate(data, shadow, home, secret)
        after = snapshot(shadow)
        before = data["target"]
        if set(before) - set(after):
            raise Failed("generator deleted files; no project files written")
        if templates(p, home)["files"] != data["template"]["files"]:
            raise Failed("generator changed effective templates")
        changes, kept = [], []
        for name, fp in after.items():
            if before.get(name) == fp:
                continue
            if name in data["inputs"] or (name in ("go.mod", "go.sum") and name in before):
                raise Failed("generator modified source/module inputs")
            if name in before and not owned(name, (root / name).read_bytes()):
                if protected(name):
                    kept.append(name)
                    continue
                raise Failed("generator collision with non-generated file: " + name)
            changes.append(name)
        if not changes:
            raise Failed("generator produced no changes; no files written")
        if data["kind"].startswith("model"):
            models = [n for n in after if n.endswith("_model_gen.go")
                      and (data["output"] == "." or n.startswith(data["output"] + "/"))]
            if not models or any(not model_fingerprint((shadow / n).read_bytes()) for n in models):
                raise Failed("generated model lacks go-lib fingerprint")
        # All collisions and deletions checked before any writes. Recheck target drift.
        revalidate(data, p)
        backup = Path(work) / "backup"
        for name in changes:
            target = inside(root, name)
            for parent in target.parents:
                if parent == root:
                    break
                if parent.exists() and not parent.is_dir():
                    raise Failed("output parent collides with a file")
            if target.exists() and not target.is_file():
                raise Failed("output file collides with a directory")
            if name in before:
                saved = backup / name
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(root / name, saved)
        written, created_dirs = [], []
        try:
            for name in sorted(changes):
                target = inside(root, name)
                missing = []
                parent = target.parent
                while not parent.exists():
                    missing.append(parent)
                    parent = parent.parent
                for directory in reversed(missing):
                    directory.mkdir()
                    created_dirs.append(directory)
                # Stage on target filesystem so rename remains atomic per file.
                with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
                    temp = Path(f.name)
                try:
                    shutil.copy2(shadow / name, temp)
                    os.replace(temp, target)
                finally:
                    temp.unlink(missing_ok=True)
                written.append(name)
        except OSError:
            for name in reversed(written):
                if name in before:
                    shutil.copy2(shadow.parent / "backup" / name, root / name)
                else:
                    (root / name).unlink()
            for directory in reversed(created_dirs):
                directory.rmdir()
            raise Failed("copy failed; rollback attempted") from None
    return {"status": "PASS", "plan_id": identity, "written": sorted(changes), "protected": kept,
            "note": "Generated stubs only; business implementation is not complete."}

def verify(args, p):
    root = Path(args.project).absolute()
    if root.resolve() != root:
        raise Blocked("project path must not traverse symlinks")
    snapshot(root)
    checks = []
    gofmt = binary("gofmt")
    candidates = sorted(str(root / n) for n in snapshot(root) if n.endswith(".go"))
    for start in range(0, len(candidates), 100):
        output = run([gofmt["path"], "-l", *candidates[start:start + 100]], root)
        checks.append({"check": "gofmt", "status": "FAIL" if output.strip() else "PASS",
                       "paths": output.splitlines()})
    issues = []
    for path in candidates:
        text = Path(path).read_text(encoding="utf-8")
        for line, content in enumerate(text.splitlines(), 1):
            if re.search(r"\b(?:fmt\.Print|log\.Print|TODO|panic\()", content):
                issues.append({"path": str(Path(path).relative_to(root)), "line": line,
                               "rule": "logging/stub/panic candidate; manual review"})
            for key in re.findall(r'"(cache:[^"\n]*)"', content):
                if len(key.encode()) > p["cache_key_max_bytes"]:
                    issues.append({"path": str(Path(path).relative_to(root)), "line": line,
                                   "rule": "literal cache key exceeds policy byte limit"})
    checks.append({"check": "static-candidates", "status": "WARN", "issues": issues,
                   "note": "Formatting/static heuristics cannot prove safety or dynamic cache value limits.",
                   "cache_limits": {k: v for k, v in p.items() if k.startswith("cache_")}})
    for name, selected in (("build/vet", args.run_go), ("tests", args.run_tests), ("tidy", args.tidy)):
        if not selected:
            checks.append({"check": name, "status": "SKIP", "note": "Not explicitly selected."})
    if args.run_tests:
        checks.append({"check": "tests-network", "status": "WARN", "note": "Tests may access network despite offline module flags."})
    if args.run_go or args.run_tests or args.tidy:
        go = binary("go")["path"]
        commands = []
        if args.tidy:
            commands.append(("tidy", ["mod", "tidy"]))
        if args.run_go:
            commands += [("build", ["build", "-mod=readonly", "./..."]), ("vet", ["vet", "-mod=readonly", "./..."])]
        if args.run_tests:
            commands.append(("tests", ["test", "-mod=readonly", "-count=1", "./..."]))
        for name, command in commands:
            try:
                run([go, *command], root)
                checks.append({"check": name, "status": "PASS"})
            except Failed:
                checks.append({"check": name, "status": "FAIL"})
    return {"status": "FAIL" if any(c["status"] == "FAIL" for c in checks) else "WARN", "checks": checks}

def markdown_body(text):
    lines, fence = [], None
    for line in text.splitlines():
        match = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if match:
            marks, tail = match.groups()
            if fence is None:
                fence = marks
            elif marks[0] == fence[0] and len(marks) >= len(fence) and not tail.strip():
                fence = None
            lines.append("")
        else:
            lines.append(line if fence is None and not line.startswith(("    ", "\t")) else "")
    return re.sub(r"<!--.*?-->", "", "\n".join(lines), flags=re.S), fence is not None

def anchors(body):
    result, counts = set(), {}
    headings = re.findall(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$", body, re.M)
    headings += re.findall(r"^([^\n]+)\n {0,3}(?:=+|-+)\s*$", body, re.M)
    for heading in headings:
        heading = re.sub(r"\[([^]]+)\]\([^)]*\)", r"\1", heading)
        heading = html.unescape(re.sub(r"<[^>]*>", "", heading)).lower()
        slug = "".join(c for c in heading if unicodedata.category(c)[0] in "LNM" or c in " _-")
        slug = slug.replace(" ", "-")
        index = counts.get(slug, 0)
        counts[slug] = index + 1
        result.add(slug if index == 0 else slug + "-" + str(index))
    result.update(re.findall(r'\b(?:id|name)=["\']([^"\']+)["\']', body))
    return result

def self_check(p):
    root = SKILL.parent.resolve()
    pending = [SKILL, *sorted((root / "templates").glob("*.md"))]
    documents, issues = {}, []
    rules_body, _ = markdown_body(SKILL.read_text())
    defined = set(re.findall(r"^\|\s*(R\d+)\s*\|", rules_body, re.M))
    while pending:
        path = pending.pop()
        if path in documents:
            continue
        body, unbalanced = markdown_body(path.read_text(encoding="utf-8"))
        documents[path] = body
        source = path.relative_to(root).as_posix()
        if unbalanced:
            issues.append({"source": source, "check": "fences", "message": "unclosed code fence"})
        references = set(re.findall(r"\bR\d+\b", body))
        for numbers in re.findall(r"ruleIDs\s+`([\d/ ,]+)`", body):
            references.update("R" + n for n in re.findall(r"\d+", numbers))
        for ref in sorted(references - defined):
            issues.append({"source": source, "check": "rules", "target": ref})
        links = re.findall(r"\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+[^)]*)?\)", body)
        definitions = dict(re.findall(r"^ {0,3}\[([^]]+)\]:\s*(\S+)", body, re.M))
        for label, ref in re.findall(r"\[([^]]+)\]\[([^]]*)\]", body):
            key = ref or label
            if key in definitions:
                links.append(definitions[key])
            else:
                issues.append({"source": source, "check": "links", "target": key})
        for link in links:
            link = link.strip("<>")
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            try:
                target.relative_to(root)
            except ValueError:
                issues.append({"source": source, "check": "links", "target": link})
                continue
            if not target.exists():
                issues.append({"source": source, "check": "links", "target": link})
            elif target.suffix == ".md" and target.is_file():
                pending.append(target)
                target_body, _ = markdown_body(target.read_text(encoding="utf-8"))
                if url.fragment and unquote(url.fragment) not in anchors(target_body):
                    issues.append({"source": source, "check": "anchors", "target": link})
    return {"status": "FAIL" if issues else "PASS", "issues": issues,
            "documents": sorted(p.relative_to(root).as_posix() for p in documents),
            "note": "Local prose links, Unicode heading anchors, rule references and fences only; snippets not executed."}

def parser():
    ap = JsonParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    for command in ("preflight", "plan"):
        sp = sub.add_parser(command)
        sp.add_argument("--project", required=True)
        sp.add_argument("--kind", required=True, choices=KINDS)
        sp.add_argument("--spec", required=command == "plan")
        sp.add_argument("--template-home")
        sp.add_argument("--goctl")
        if command == "plan":
            for option in ("output", "plan-file", "module", "tables", "dsn-env"):
                sp.add_argument("--" + option)
            sp.add_argument("--db-env", choices=("dev", "test", "staging", "prod"))
            sp.add_argument("--remote-approved", action="store_true")
    sp = sub.add_parser("apply")
    sp.add_argument("--plan", required=True)
    sp.add_argument("--confirm", required=True)
    sp.add_argument("--allow-network", action="store_true")
    sp.add_argument("--db-env", choices=("dev", "test", "staging", "prod"))
    sp.add_argument("--confirm-prod")
    sp = sub.add_parser("verify")
    sp.add_argument("--project", required=True)
    for option in ("run-go", "run-tests", "tidy"):
        sp.add_argument("--" + option, action="store_true")
    sub.add_parser("self-check")
    return ap

def main(argv=None):
    try:
        args = parser().parse_args(argv)
        p = policy()
        if args.command == "plan":
            result = plan(args, p)
            result = {"status": "PASS", "plan": result}
            if "datasource" in result["plan"]:
                result = json.loads(json.dumps(result))
                result["plan"]["datasource"].pop("binding")
                result["plan"]["datasource"].pop("nonce")
        elif args.command == "preflight":
            result = {"status": "PASS", "environment": preflight(args, p)}
        elif args.command == "apply":
            result = apply(args, p)
        elif args.command == "verify":
            result = verify(args, p)
        else:
            result = self_check(p)
        code = 1 if result["status"] == "FAIL" else 0
    except Failed as exc:
        result, code = {"status": "FAIL", "message": str(exc)}, 1
    except (Blocked, OSError, ValueError, KeyError, TypeError, tarfile.TarError) as exc:
        # Generic errors can embed untrusted plan/spec content; never replay them.
        message = str(exc) if isinstance(exc, Blocked) else "invalid input, policy, plan or environment (details suppressed)"
        result, code = {"status": "BLOCKED", "message": message}, 2
    encoded = json.dumps(result, ensure_ascii=False)
    if 'args' in locals() and args.command == "plan" and args.dsn_env:
        secret = os.environ.get(args.dsn_env)
        if secret:
            encoded = encoded.replace(json.dumps(secret, ensure_ascii=False)[1:-1], "<REDACTED_DSN>")
    print(encoded)
    return code

if __name__ == "__main__":
    sys.exit(main())

