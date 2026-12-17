#!/usr/bin/env python3
"""Formal, stdlib-only Markdown template regressions.

Run: python3 -B go-frame/scripts/test_templates.py
Real cached-dependency smoke: GO_FRAME_TEMPLATE_SMOKE=1 python3 -B ...
Only TemporaryDirectory is written by the tests. No downloads, replace modules,
external DB/Redis, or production credentials. Generated API/Model skeletons use
real go_frame.py plan/apply. RPC message types below are explicitly fixture-only:
RPC adapter tests are NOT transport, zrpc registration, or routing evidence.

Redis/Auth regressions always exercise the current extracted template snapshot.
Source and executed-file hashes bind a single offline, race-enabled test run.
No template fixes, patched variants, or raw-source fallbacks are permitted.
P1-01 create guards/race; P1-02 Handler; P1-03 REST public errors; P1-04 RPC
mapping; P1-05 cache-aside; P1-06 Model boundaries; P1-07 Redis/Auth/config.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('handler', 'svc-context', 'testing', 'errors', 'redis', 'jwt',
         'model', 'config', 'etc-yaml')
MODULE = 'example.com/app'
DEPS = {
    'github.com/your-org/go-libs/go-lib': 'v0.13.14',
    'github.com/your-org/go-libs/api-sdk': 'v1.4.54',
    'github.com/zeromicro/go-zero': 'v1.10.3',
    'google.golang.org/grpc': 'v1.84.0',
    'github.com/go-playground/validator/v10': 'v10.30.5',
    'github.com/redis/go-redis/v9': 'v9.23.0',
    'github.com/golang-jwt/jwt/v4': 'v4.5.2',
    'github.com/go-sql-driver/mysql': 'v1.10.0',
}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def fences(text):
    """CommonMark-style fence lengths; inner fences cannot close longer ones."""
    opened = None
    result = []
    for number, line in enumerate(text.splitlines(), 1):
        match = re.match(r'^ {0,3}(`{3,}|~{3,})(.*)$', line)
        if opened:
            char, length, language, start, lines = opened
            if (match and match[1][0] == char and len(match[1]) >= length
                    and not match[2].strip()):
                result.append((language, start, '\n'.join(lines) + '\n'))
                opened = None
            else:
                lines.append(line)
        elif match:
            opened = (match[1][0], len(match[1]), match[2].strip(), number, [])
    if opened:
        raise ValueError(f'unclosed fence at line {opened[3]}')
    return result

def capture():
    paths = [ROOT / 'templates' / (n + '.md') for n in NAMES]
    paths += [ROOT / 'SKILL.md', ROOT / 'scripts/go_frame.py',
              ROOT / 'doc/1.10.1.tar.gz']
    data = {str(p.relative_to(ROOT)): p.read_bytes() for p in paths}
    # Detect concurrent edits during capture, before materializing any fixture.
    for p in paths:
        if p.read_bytes() != data[str(p.relative_to(ROOT))]:
            raise AssertionError('source drift during capture: ' + str(p))
    return data

def block(source, name, marker, language='go'):
    matches = [code for lang, _, code in fences(source[f'templates/{name}.md'].decode())
               if lang == language and marker in code]
    if len(matches) != 1:
        raise AssertionError(f'{name}: expected unique {language} block {marker!r}, got {len(matches)}')
    return matches[0].replace('<module>', MODULE)

def put(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8')

def adapt_generated_handler(text, old, new):
    """Exact generated Handler contract increments, never Redis/Auth repairs."""
    if text.count(old) != 1:
        raise AssertionError('generated Handler contract shape drift: ' + old[:80])
    return text.replace(old, new, 1)

class StaticTemplates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = capture()

    def test_01_markdown_fences(self):
        for name in NAMES:
            with self.subTest(template=name):
                parsed = fences(self.source[f'templates/{name}.md'].decode())
                self.assertTrue(parsed)
                self.assertTrue(any(lang == 'go' for lang, _, _ in parsed))

    def test_02_fence_parser_rejects_unclosed_and_keeps_nested(self):
        with self.assertRaises(ValueError):
            fences('```go\npackage main\n')
        self.assertEqual(fences('````markdown\n```go\nx\n```\n````\n')[0][2],
                         '```go\nx\n```\n')

    def test_03_cross_template_interfaces(self):
        model_code = block(self.source, 'model', 'type XxxModel interface')
        exists = model_code.split('func (c *customXxxModel) ExistsByKey(')[1].split('\n}')[0]
        self.assertNotIn('"is_deleted"', exists)
        self.assertNotIn('"status"', exists)
        self.assertIn('CountCtx(ctx, where)', model_code)
        self.assertIn('GetsByWhereLimitWithOrderByCtx(ctx, where', model_code)
        checks = {
            'handler': ('XxxModel.ExistsByKey(l.ctx, req.Key)', 'OrderCache.Get(l.ctx, req.ID)',
                        'OrderCache.Put(l.ctx, req.ID, dto, l.svcCtx.OrderCacheTTL)',
                        'RequestParseError{Err: err}', 'erroradapter.ToREST(err)'),
            'model': ('ExistsByKey(ctx context.Context, key string) (bool, error)',
                      'NewXxxModel(conn sqlx.SqlConn, c cache.CacheConf, opts ...cache.Option)',
                      'ExistsByWhereCtx(ctx, basemodel.Where{"key": key})'),
            'svc-context': ('OrderCache    projectredis.OrderDetailCache',
                            'Auth          *auth.Service', 'sc.Auth = authSvc',
                            'NewServiceContext(c config.Config, orders OrderDependencies)'),
            'redis': ('var _ auth.SessionStore = (*Client)(nil)',
                      'Get(context.Context, string) (OrderDetailDTO, bool, error)',
                      'Put(context.Context, string, OrderDetailDTO, time.Duration) error'),
            'jwt': ('Put(ctx context.Context, identity Identity, token string, ttl time.Duration) error',
                    'Matches(ctx context.Context, identity Identity, token string) (bool, error)',
                    'Revoke(ctx context.Context, identity Identity, token string) (bool, error)'),
            'errors': ('func ToREST(err error) error', 'func ToRPC(err error) error',
                       'func FromRPC(err error) error', 'type PublicErrorDTO struct'),
        }
        for name, tokens in checks.items():
            for token in tokens:
                with self.subTest(template=name, signature=token):
                    self.assertIn(token, self.source[f'templates/{name}.md'].decode())

    def test_04_role_blocks_are_independent_packages(self):
        for marker in ('MerchantLimit struct', 'zrpc.RpcServerConf', 'RedisConf businessredis.Config'):
            # The lightweight block shares a marker with REST: select by shape below.
            codes = [c for lang, _, c in fences(self.source['templates/config.md'].decode())
                     if lang == 'go' and marker in c]
            self.assertTrue(codes)
            for code in codes:
                self.assertEqual(len(re.findall(r'^package ', code, re.M)), 1)
        self.assertEqual(len([c for l, _, c in fences(self.source['templates/config.md'].decode()) if l == 'go']), 3)

    def test_05_existing_tests_target_real_logic_and_adapters(self):
        for marker in ('func TestCreateXxxLogic_CreateXxx', 'func TestGetOrderLogic_CacheAside',
                       'func TestCreateXxxHandler_Component', 'func TestUnaryCodeError',
                       'func TestBoundaryMappings'):
            with self.subTest(test=marker):
                self.assertIn('t.', block(self.source, 'testing', marker))
        code = block(self.source, 'testing', 'func TestCreateXxxLogic_CreateXxx')
        self.assertIn('NewCreateXxxLogic(ctx, sc).CreateXxx(tc.req)', code)
        self.assertIn('tc.wantExists', code)
        self.assertIn('tc.wantAdds', code)

    def test_06_current_redis_options_and_auth_success_guards(self):
        redis = block(self.source, 'redis', 'func New(conf')
        auth = block(self.source, 'jwt', 'func (a *Service) Issue')
        with self.subTest(actual_redis_method='New'):
            constructor = redis.split('func New(conf', 1)[1].split('\n}', 1)[0]
            self.assertIn('r, err := base.New(conf)', constructor)
            clone = re.search(r'(\w+)\s*:=\s*\*r\.Client\.Options\(\)', constructor)
            self.assertIsNotNone(clone, 'current Redis constructor must clone native options')
            options = clone[1]
            self.assertLess(constructor.index('base.New(conf)'), clone.start())
            self.assertRegex(constructor, rf'{options}\.ContextTimeoutEnabled\s*=\s*true')
            self.assertIn(f'goredis.NewClient(&{options})', constructor)
            self.assertNotRegex(constructor, r'Options\(\)\.\w+\s*=')
        guards = (
            ('Issue', 'return TokenInfo{AccessToken:', 'TokenInfo{}'),
            ('Validate', 'return VerifiedIdentity{Identity:', 'VerifiedIdentity{}'),
            ('Logout', 'return nil', ''),
        )
        for method, success, zero in guards:
            with self.subTest(actual_auth_method=method):
                body = auth.split(f'func (a *Service) {method}(', 1)[1].split('\n}', 1)[0]
                returned = f'{zero}, err' if zero else 'err'
                self.assertRegex(body, rf'if err := ctx\.Err\(\); err != nil\s*\{{\s*return {re.escape(returned)}\s*\}}\s*{re.escape(success)}')
        middleware = auth.split('func (a *Service) Middleware(', 1)[1]
        self.assertRegex(middleware, r'if err := r\.Context\(\)\.Err\(\); err != nil\s*\{\s*reject\(w, r, err\); return\s*\}\s*next\(')

    def test_07_policy_and_generation_boundaries(self):
        skill = self.source['SKILL.md'].decode()
        policy = json.loads(re.search(r'<!-- go-frame-policy -->\s*```json\s*(.*?)\n```', skill, re.S)[1])
        self.assertGreater(policy['cache_key_max_bytes'], 0)
        self.assertGreater(policy['cache_value_max_bytes'], 0)
        self.assertIn('go-frame-policy', self.source['scripts/go_frame.py'].decode())
        self.assertIn('不手造', self.source['templates/model.md'].decode())
        self.assertNotIn('replace ', '\n'.join(f'{k} {v}' for k, v in DEPS.items()))

    def test_08_configuration_environment_chain(self):
        load = block(self.source, 'etc-yaml', 'func loadConfig')
        self.assertIn('conf.UseEnv()', load)
        for field in ('c.MySQL.DataSource', 'c.Auth.AccessSecret', 'c.Auth.AccessExpire', 'c.MerchantLimit'):
            self.assertIn(field, load)
        self.assertIn('${JWT_SECRET}', block(self.source, 'etc-yaml', 'Auth:', 'yaml'))

    def test_09_unsigned_ids_and_checked_dto_conversion(self):
        self.assertEqual(DDL.count('`id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT'), 2)
        self.assertNotIn('`id` BIGINT NOT NULL', DDL)
        for marker in ('type GetXxxLogic struct', 'func (l *GetXxxRpcLogic)'):
            code = block(self.source, 'handler', marker)
            guard = 'row == nil || row.Id == 0 || row.Id > math.MaxInt64'
            self.assertIn('"math"', code)
            self.assertIn(guard, code)
            self.assertLess(code.index(guard), code.index('Id: int64(row.Id)'))
            self.assertNotIn('Id: row.Id', code)
        model = block(self.source, 'model', 'type XxxModel interface')
        self.assertIn('Items    []*Xxx', model)
        self.assertIn('SoftDelete(ctx context.Context, id int64)', model)
        self.assertIn('result.LastInsertId()', model)

API = '''syntax = "v1"
type GetXxxRequest { Key string `form:"key"` }
type GetXxxResponse { Id int64 `json:"id"` }
type CreateXxxRequest {
 Key string `json:"key"`
 Name string `json:"name"`
 Status int64 `json:"status"`
}
type CreateXxxResponse { Id int64 `json:"id"` }
type GetOrderRequest { ID string `form:"id"` }
type GetOrderResponse { ID string `json:"id"`; Status string `json:"status"` }
service fixture-api {
 @doc "Fixture query"
 @handler GetXxx
 get /xxx (GetXxxRequest) returns (GetXxxResponse)
 @doc "Fixture create"
 @handler CreateXxx
 post /xxx (CreateXxxRequest) returns (CreateXxxResponse)
 @doc "Fixture cache query"
 @handler GetOrder
 get /order (GetOrderRequest) returns (GetOrderResponse)
}
'''.replace('`json:"id"`; Status', '`json:"id"`\n Status')
# Team R10 DDL: real goctl must generate uint64 IDs without rewriting _gen.go.
# Confirmed REST/RPC DTOs stay int64: only positive, bounded IDs may cross.
# No signed fixture fallback or template-source repair is permitted.
DDL = '''CREATE TABLE `xxx` (
 `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 `ctime` INT NOT NULL DEFAULT 0, `utime` INT NOT NULL DEFAULT 0,
 `key` VARCHAR(64) NOT NULL, `name` VARCHAR(64) NOT NULL,
 `status` BIGINT NOT NULL DEFAULT 1, `is_deleted` BIGINT NOT NULL DEFAULT 0,
 PRIMARY KEY (`id`), UNIQUE KEY `uk_key` (`key`)
);
CREATE TABLE `account` (
 `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
 `ctime` INT NOT NULL DEFAULT 0, `utime` INT NOT NULL DEFAULT 0,
 `balance` BIGINT NOT NULL DEFAULT 0, `is_deleted` BIGINT NOT NULL DEFAULT 0,
 PRIMARY KEY (`id`)
);
'''

MODEL_TEST = r'''package model
import (
 "context"
 "database/sql"
 "errors"
 "fmt"
 "math"
 "testing"
 "github.com/zeromicro/go-zero/core/stores/sqlx"
 "github.com/go-sql-driver/mysql"
)
func TestModelGuardsAndDriverClassification(t *testing.T) {
 // Guard paths must stop before touching the real generated BaseModel.
 m:=&customXxxModel{defaultXxxModel:&defaultXxxModel{BaseModel:nil}}
 ctx:=context.Background()
 for _, run:=range []func() error{
  func()error{_,e:=m.GetByKey(ctx,"");return e},
  func()error{_,e:=m.ExistsByKey(ctx,"");return e},
  func()error{_,e:=m.Add(ctx,nil);return e},
  func()error{return m.SoftDelete(ctx,0)},
  func()error{_,e:=m.ListByStatus(ctx,1,0,1);return e},
  func()error{_,e:=m.ListByStatus(ctx,1,1,101);return e},
  func()error{_,e:=m.ListByStatus(ctx,1,math.MaxUint64,100);return e},
 } { if !errors.Is(run(),ErrInvalidModelInput){t.Fatal("missing model guard")} }
 if !IsDuplicateKey(fmt.Errorf("wrapped: %w",&mysql.MySQLError{Number:1062})) || IsDuplicateKey(errors.New("1062")){t.Fatal("driver classification")}
}
type resultFixture struct{ n int64; err error }
func(r resultFixture) LastInsertId()(int64,error){return r.n,r.err}
func(r resultFixture) RowsAffected()(int64,error){return r.n,r.err}
type sessionFixture struct{ sqlx.Session; calls int; failAt int }
func(s *sessionFixture) ExecCtx(ctx context.Context, query string, args ...any)(sql.Result,error){
 s.calls++
 if len(args)!=4 {return nil,errors.New("parameter mismatch")}
 if s.calls==s.failAt{return resultFixture{n:0},nil};return resultFixture{n:1},nil
}
type connFixture struct{ sqlx.SqlConn; session *sessionFixture; rolledBack bool }
func(c *connFixture) TransactCtx(ctx context.Context, fn func(context.Context,sqlx.Session)error)error{
 err:=fn(ctx,c.session);c.rolledBack=err!=nil;return err
}
func TestTransferActualMethod(t *testing.T){
 for _,fail:=range []int{0,1,2}{t.Run(fmt.Sprint(fail),func(t *testing.T){
  c:=&connFixture{session:&sessionFixture{failAt:fail}}
  m:=&customAccountModel{conn:c}
  r,e:=m.Transfer(context.Background(),1,2,10)
  if fail==0 {if e!=nil||r==nil||!r.Committed||c.rolledBack{t.Fatal("commit result")}} else {
   if e==nil||r!=nil||!c.rolledBack||c.session.calls!=fail{t.Fatal("failed step did not stop")}
  }
 })}
 for _,r:=range []sql.Result{nil,resultFixture{n:0},resultFixture{n:2},resultFixture{err:errors.New("result")}}{
  if requireOne(r)==nil{t.Fatal("invalid RowsAffected accepted")}
 }
}
'''

# These fixtures supply only dependency rows/carriers, never repair template code.
REST_UNSIGNED_TEST = r'''package handler
import (
 "context"
 "encoding/json"
 "math"
 "net/http"
 "net/http/httptest"
 "testing"
 "example.com/app/internal/erroradapter"
 "example.com/app/internal/svc"
 "example.com/app/internal/types"
 "example.com/app/model"
 "github.com/go-playground/validator/v10"
 "github.com/zeromicro/go-zero/rest/httpx"
 "github.com/your-org/go-libs/go-lib/lib"
)
type unsignedQueryModel struct { model.XxxModel; row *model.Xxx; ctx context.Context; calls int }
func(m *unsignedQueryModel)GetByKey(ctx context.Context,key string)(*model.Xxx,error){
 if ctx!=m.ctx||key!="fixture"{panic("query ctx/key mismatch")};m.calls++;return m.row,nil
}
func TestGetXxxHandlerUnsignedBoundedDTO(t *testing.T){
 httpx.SetErrorHandlerCtx(erroradapter.REST(
  func(e *lib.CodeError)int{return e.Code},
  func(e *lib.CodeError)any{return erroradapter.PublicData(e)},
  erroradapter.PublicData(types.ErrInvalidInput),erroradapter.PublicData(types.ErrInternal),
 ));defer httpx.SetErrorHandlerCtx(nil)
 for _,tc:=range []struct{name string;id uint64;reject bool}{
  {"one",1,false},{"max-int64",math.MaxInt64,false},
  {"max-int64-plus-one",uint64(math.MaxInt64)+1,true},{"zero",0,true},
 }{t.Run(tc.name,func(t *testing.T){
  ctx:=context.Background();m:=&unsignedQueryModel{row:&model.Xxx{Id:tc.id},ctx:ctx}
  sc:=&svc.ServiceContext{XxxModel:m,Validator:validator.New()}
  req:=httptest.NewRequest(http.MethodGet,"/xxx?key=fixture",nil).WithContext(ctx)
  w:=httptest.NewRecorder();GetXxxHandler(sc)(w,req)
  if m.calls!=1{t.Fatal("expected one actual Logic model query")}
  if tc.reject{
   if w.Code!=http.StatusInternalServerError{t.Fatalf("status=%d body=%s",w.Code,w.Body.String())}
   var dto erroradapter.PublicErrorDTO
   if err:=json.Unmarshal(w.Body.Bytes(),&dto);err!=nil{t.Fatal(err)}
   // Compare the entire fixed public payload; no overflow ID or dependency details.
   expected:=httptest.NewRecorder();httpx.ErrorCtx(ctx,expected,types.ErrInternal)
   if w.Body.String()!=expected.Body.String(){t.Fatalf("not fixed Internal: %s",w.Body.String())}
  }else{
   var dto types.GetXxxResponse
   if err:=json.Unmarshal(w.Body.Bytes(),&dto);err!=nil{t.Fatal(err)}
   if w.Code!=http.StatusOK||dto.Id<=0||uint64(dto.Id)!=tc.id{t.Fatalf("DTO=%+v status=%d",dto,w.Code)}
  }
 })}
}
'''
RPC_UNSIGNED_TEST = r'''package logic
import (
 "context"
 "errors"
 "math"
 "testing"
 "example.com/app/internal/erroradapter"
 "example.com/app/internal/svc"
 "example.com/app/model"
 "example.com/app/pb"
 "github.com/zeromicro/go-zero/core/logx"
 "github.com/your-org/go-libs/go-lib/lib"
 "google.golang.org/grpc"
 "google.golang.org/grpc/codes"
 "google.golang.org/grpc/status"
)
type unsignedQueryModel struct { model.XxxModel; row *model.Xxx; ctx context.Context; calls int }
func(m *unsignedQueryModel)GetByKey(ctx context.Context,key string)(*model.Xxx,error){
 if ctx!=m.ctx||key!="fixture"{panic("query ctx/key mismatch")};m.calls++;return m.row,nil
}
func TestGetXxxRPCUnsignedBoundedDTO(t *testing.T){
 for _,tc:=range []struct{name string;id uint64;reject bool}{
  {"one",1,false},{"max-int64",math.MaxInt64,false},
  {"max-int64-plus-one",uint64(math.MaxInt64)+1,true},{"zero",0,true},
 }{t.Run(tc.name,func(t *testing.T){
  ctx:=context.Background();m:=&unsignedQueryModel{row:&model.Xxx{Id:tc.id},ctx:ctx}
  l:=&GetXxxRpcLogic{Logger:logx.WithContext(ctx),ctx:ctx,svcCtx:&svc.ServiceContext{XxxModel:m}}
  resp,err:=l.GetXxx(&pb.GetXxxRequest{Key:"fixture"})
  if m.calls!=1{t.Fatal("expected one actual RPC model query")}
  if tc.reject{
   var domain *lib.CodeError
   if resp!=nil||!errors.As(err,&domain)||domain==nil||domain.Code!=int(codes.Internal)||domain.Message!="internal error"{t.Fatalf("not fixed Internal: resp=%v err=%v",resp,err)}
   wireResp,wireErr:=erroradapter.UnaryCodeError()(ctx,&pb.GetXxxRequest{Key:"fixture"},&grpc.UnaryServerInfo{},
    func(context.Context,any)(any,error){return resp,err})
   if wireResp!=nil{t.Fatal("adapter returned rejected response")}
   mapped:=status.Convert(wireErr)
   if mapped.Code()!=codes.Internal||mapped.Message()!="internal error"{t.Fatalf("RPC adapter=%v",mapped)}
  }else if err!=nil||resp==nil||resp.Id<=0||uint64(resp.Id)!=tc.id{t.Fatalf("DTO=%v err=%v",resp,err)}
 })}
}
'''

AUTH_TEST = r'''package auth
import("context";"errors";"testing";"time";"net/http";"net/http/httptest";"strings";
 "github.com/golang-jwt/jwt/v4")
type storeFixture struct{token string; putErr,matchErr,revokeErr error; cancel func(); phase string; calls int}
func(s *storeFixture) Put(ctx context.Context,id Identity,token string,ttl time.Duration)error{
 s.calls++;if ttl<=0||ttl>time.Minute{panic("TTL")};s.token=token
 if s.phase=="issue"{s.cancel()};return s.putErr
}
func(s *storeFixture) Matches(ctx context.Context,id Identity,token string)(bool,error){
 s.calls++;if s.phase=="validate"{s.cancel()};return token==s.token,s.matchErr
}
func(s *storeFixture) Revoke(ctx context.Context,id Identity,token string)(bool,error){
 s.calls++;if s.phase=="logout"{s.cancel()};if s.revokeErr!=nil{return false,s.revokeErr}
 if token==s.token{s.token="";return true,nil};return false,nil
}
type accountFixture struct{active bool;err error}
func(a accountFixture) Active(context.Context,AccountID,Role)(bool,error){return a.active,a.err}
func service(t *testing.T,s *storeFixture)*Service{
 t.Helper();a,e:=New(Config{AccessSecret:"fixture-only-nonproduction-key",AccessExpire:60},s,accountFixture{active:true})
 if e!=nil{t.Fatal(e)};return a
}
func TestAuthIdentityAndFailClosed(t *testing.T){
 for _,id:=range []string{"","0","-1","01","9223372036854775808","x"}{
  t.Run("id-"+id,func(t *testing.T){if _,e:=ParseAccountID(id);e==nil{t.Fatal("invalid id")}})
 }
 for _,role:=range []Role{RoleDefault,RoleStaff,RoleCustomer}{
  t.Run("role-"+string(role),func(t *testing.T){
   s:=&storeFixture{};a:=service(t,s);ctx:=context.Background()
   first,e:=a.Issue(ctx,"9223372036854775807",role,true);if e!=nil{t.Fatal(e)}
   next,e:=a.Issue(ctx,"9223372036854775807",role,true);if e!=nil||first.AccessToken==next.AccessToken{t.Fatal("jti")}
   if e=a.Logout(ctx,first.AccessToken);e!=nil||s.token!=next.AccessToken{t.Fatal("stale logout")}
   identity,e:=a.Validate(ctx,next.AccessToken);if e!=nil||identity.Role!=role||!identity.Temporary{t.Fatal("identity")}
   s.matchErr=errors.New("private");if _,e=a.Validate(ctx,next.AccessToken);!errors.Is(e,ErrUnavailable){t.Fatal("store failure")}
   s.revokeErr=errors.New("private");if e=a.Logout(ctx,next.AccessToken);!errors.Is(e,ErrUnavailable){t.Fatal("revoke failure")}
  })
 }
 s:=&storeFixture{putErr:errors.New("private")};a:=service(t,s)
 if info,e:=a.Issue(context.Background(),"1",RoleDefault,false);!errors.Is(e,ErrUnavailable)||info.AccessToken!=""{t.Fatal("write fail open")}
}
func TestAuthRejectMalformedClaims(t *testing.T){
 s:=&storeFixture{};a:=service(t,s)
 for _,id:=range []any{float64(1),"0","01","9223372036854775808"}{
  claims:=jwt.MapClaims{"account_id":id,"exp":time.Now().Add(time.Minute).Unix(),"iat":time.Now().Unix(),"jti":strings.Repeat("a",32)}
  token,_:=jwt.NewWithClaims(jwt.SigningMethodHS256,claims).SignedString([]byte(a.cfg.AccessSecret))
  if _,e:=a.Validate(context.Background(),token);e==nil{t.Fatal("invalid claim")}
 }
 for _,method:=range []*jwt.SigningMethodHMAC{jwt.SigningMethodHS384,jwt.SigningMethodHS512}{
  token,_:=jwt.NewWithClaims(method,jwt.MapClaims{"account_id":"1"}).SignedString([]byte(a.cfg.AccessSecret))
  if _,e:=a.Validate(context.Background(),token);e==nil{t.Fatal("algorithm")}
 }
 if s.calls!=0{t.Fatal("malformed claims hit backend")}
 r:=httptest.NewRequest(http.MethodGet,"/",nil)
 r.Header.Add("Authorization","Bearer a");r.Header.Add("Authorization","Bearer b")
 if _,e:=BearerToken(r);e==nil{t.Fatal("multiple credentials")}
}
'''
AUTH_CANCEL_TEST = r'''package auth
import("context";"errors";"testing";"net/http";"net/http/httptest")
func TestAuthSuccessExitCancellation(t *testing.T){
 for _,phase:=range []string{"issue","validate","logout"}{t.Run(phase,func(t *testing.T){
  s:=&storeFixture{};a:=service(t,s);token,e:=a.Issue(context.Background(),"1",RoleStaff,false);if e!=nil{t.Fatal(e)}
  ctx,cancel:=context.WithCancel(context.Background());defer cancel();s.cancel=cancel;s.phase=phase
  switch phase{
  case "issue": info,err:=a.Issue(ctx,"1",RoleStaff,false);if !errors.Is(err,context.Canceled)||info.AccessToken!=""{t.Fatal("canceled issue returned success")}
  case "validate": id,err:=a.Validate(ctx,token.AccessToken);if !errors.Is(err,context.Canceled)||id.AccountID!=""{t.Fatal("canceled validate returned identity")}
  case "logout":if err:=a.Logout(ctx,token.AccessToken);!errors.Is(err,context.Canceled){t.Fatal("canceled logout returned success")}
   }
 })}
}
// Cancel at the native-identity context seam AFTER real Validate succeeds.
// This isolates Middleware's final guard instead of re-testing Validate's guard.
type cancelOnIdentityContext struct{context.Context;cancel context.CancelFunc}
func(c cancelOnIdentityContext)Value(key any)any{
 if key=="account_id"{c.cancel()};return c.Context.Value(key)
}
func TestAuthMiddlewareNextCancellation(t *testing.T){
 s:=&storeFixture{};a:=service(t,s)
 token,e:=a.Issue(context.Background(),"1",RoleStaff,false);if e!=nil{t.Fatal(e)}
 for _,cancelAtIdentity:=range []bool{false,true}{t.Run(map[bool]string{false:"active",true:"canceled-before-next"}[cancelAtIdentity],func(t *testing.T){
  ctx,cancel:=context.WithCancel(context.Background());defer cancel()
  ctx=context.WithValue(ctx,"account_id","1")
  ctx=context.WithValue(ctx,"account_type",string(RoleStaff))
  ctx=context.WithValue(ctx,"tmp_account",false)
  if cancelAtIdentity{ctx=cancelOnIdentityContext{Context:ctx,cancel:cancel}}
  req:=httptest.NewRequest(http.MethodGet,"/",nil).WithContext(ctx)
  req.Header.Set("Authorization","Bearer "+token.AccessToken)
  nextCalls,rejectCalls:=0,0;var rejected error
  reject:=func(w http.ResponseWriter,r *http.Request,err error){rejectCalls++;rejected=err}
  next:=func(w http.ResponseWriter,r *http.Request){nextCalls++;id,err:=GetIdentity(r.Context());if err!=nil||id.AccountID!="1"{t.Fatal("identity propagation")}}
  a.Middleware(reject)(next)(httptest.NewRecorder(),req)
  if cancelAtIdentity{if nextCalls!=0||rejectCalls!=1||!errors.Is(rejected,context.Canceled){t.Fatal("canceled middleware called next or lost cancellation")}}else if nextCalls!=1||rejectCalls!=0{t.Fatal("active middleware did not call next")}
 })}
}
'''
REDIS_TEST = r'''package redis
import("context";"errors";"testing";"time";"strings";"net";
 "example.com/app/auth";"github.com/redis/go-redis/v9";
 base "github.com/your-org/go-libs/go-lib/redis")
// Hook is a backend seam on the REAL native client. No mock private module or
// fake wrapper business logic; command dispatch executes actual scene methods.
type commandHook struct{run func(context.Context,redis.Cmder)error}
func(h commandHook) DialHook(next redis.DialHook)redis.DialHook{return func(context.Context,string,string)(net.Conn,error){panic("network forbidden")}}
func(h commandHook) ProcessHook(next redis.ProcessHook)redis.ProcessHook{return h.run}
func(h commandHook) ProcessPipelineHook(next redis.ProcessPipelineHook)redis.ProcessPipelineHook{return func(context.Context,[]redis.Cmder)error{panic("unexpected pipeline")}}
func TestRedisSceneBoundaries(t *testing.T){
 c,e:=New(&base.Config{Address:"fixture.invalid:6379",MaxRetries:-1},Limits{KeyBytes:44,ValueBytes:64});if e!=nil{t.Fatal(e)};defer c.Close()
 ctx,cancel:=context.WithCancel(context.Background());defer cancel();calls:=0
 c.r.AddHook(commandHook{run:func(got context.Context,cmd redis.Cmder)error{
  calls++;if got!=ctx{t.Fatal("context mismatch")}
  switch cmd.Name(){
  case "set":cmd.(*redis.StatusCmd).SetVal("OK")
  case "get":cmd.(*redis.StringCmd).SetVal(`{"id":"42","status":"cached"}`)
  case "getdel":cmd.(*redis.StringCmd).SetVal("proof")
  case "eval":cmd.(*redis.Cmd).SetVal(int64(0))
  case "del":cmd.(*redis.IntCmd).SetVal(1)
  default:t.Fatalf("unexpected %s",cmd.Name())
  };return nil
 }})
 for _,n:=range []int{63,64,65}{t.Run("value-"+strings.Repeat("x",n-63),func(t *testing.T){
  before:=calls;err:=c.PutStatus(ctx,"42",strings.Repeat("x",n),time.Minute)
  if n>64{if !errors.Is(err,ErrInput)||calls!=before{t.Fatal("oversize called backend")}}else if err!=nil{t.Fatal(err)}
 })}
 if e=c.PutStatus(ctx,"42","x",0);!errors.Is(e,ErrInput){t.Fatal("permanent TTL")}
 for _,n:=range []int{32,33}{ // prefix myt:api:sta: = 12 bytes
  _,err:=c.key("sta",strings.Repeat("x",n));if (n==33)!=(err!=nil){t.Fatal("key budget")}
 }
 dto,hit,e:=c.Orders().Get(ctx,"42");if e!=nil||!hit||dto.ID!="42"||dto.Status!="cached"{t.Fatal("DTO")}
 if proof,hit,e:=c.ConsumeProof(ctx,"42");e!=nil||!hit||proof!="proof"{t.Fatal("GETDEL")}
 id:=auth.Identity{AccountID:"1",Role:auth.RoleStaff}
 if ok,e:=c.Revoke(ctx,id,"old");e!=nil||ok{t.Fatal("compare-delete result")}
 if e=c.Orders().Invalidate(ctx,"42");e!=nil{t.Fatal(e)}
}
func TestRedisMissAndFailureAreDistinct(t *testing.T){
 for _,failure:=range []error{redis.Nil,errors.New("private")}{t.Run(failure.Error(),func(t *testing.T){
  c,e:=New(&base.Config{Address:"fixture.invalid:6379"},Limits{44,64});if e!=nil{t.Fatal(e)};defer c.Close()
  c.r.AddHook(commandHook{run:func(ctx context.Context,cmd redis.Cmder)error{return failure}})
  _,hit,e:=c.Status(context.Background(),"42")
  if hit{t.Fatal("failure hit")};if errors.Is(failure,redis.Nil){if e!=nil{t.Fatal("miss is error")}}else if e==nil{t.Fatal("failure is miss")}
 })}
}
'''
REDIS_OPTIONS_TEST = r'''package redis
import("testing";"time";base "github.com/your-org/go-libs/go-lib/redis")
func TestNativeOptionsClone(t *testing.T){
for _,tc:=range []struct{name string;maxRetries int}{{"disabled",-1},{"default",0},{"explicit",2}}{
t.Run(tc.name,func(t *testing.T){
conf:=&base.Config{Address:"fixture.invalid:6379",Db:3,Username:"fixture",Password:"fixture-only",MaxRetries:tc.maxRetries,
DialTimeout:2*time.Second,ReadTimeout:3*time.Second,WriteTimeout:4*time.Second,PoolTimeout:5*time.Second,PoolSize:7}
original:=*conf
baseline,e:=base.New(conf);if e!=nil{t.Fatal(e)};defer baseline.Close()
want:=baseline.Client.Options()
c,e:=New(conf,Limits{44,64});if e!=nil{t.Fatal(e)};defer c.Close();o:=c.r.Options()
if *conf!=original{t.Fatal("constructor mutated caller config")}
if want.ContextTimeoutEnabled{t.Fatal("base options unexpectedly enabled context timeout")}
if o==want{t.Fatal("options alias")}
if o.MaxRetries!=want.MaxRetries{t.Fatalf("retry contract drift: input=%d base normalized=%d constructor=%d",tc.maxRetries,want.MaxRetries,o.MaxRetries)}
if !o.ContextTimeoutEnabled||o.Addr!=conf.Address||o.DB!=3||o.Username!=conf.Username||o.Password!=conf.Password||
o.DialTimeout!=conf.DialTimeout||o.ReadTimeout!=conf.ReadTimeout||o.WriteTimeout!=conf.WriteTimeout||o.PoolTimeout!=conf.PoolTimeout||o.PoolSize!=7{t.Fatal("native options lost or context timeout disabled")}
t.Logf("input MaxRetries=%d base normalized=%d constructor=%d; context timeout enabled, caller config unchanged, options independent, connection and deadlines preserved",tc.maxRetries,want.MaxRetries,o.MaxRetries)
})
}
}
'''

CONFIG_TEST = r'''package svc
import("testing";"time";"context";"example.com/app/auth";"example.com/app/internal/config"; projectredis "example.com/app/lib/redis")
type nilCache struct{}
func(*nilCache)Get(context.Context,string)(projectredis.OrderDetailDTO,bool,error){panic("unexpected")}
func(*nilCache)Put(context.Context,string,projectredis.OrderDetailDTO,time.Duration)error{panic("unexpected")}
func(*nilCache)Invalidate(context.Context,string)error{panic("unexpected")}
func TestServiceTypedNilGuards(t *testing.T){
 var cache *nilCache
 if _,e:=NewServiceContext(config.Config{},OrderDependencies{Cache:cache,TTL:time.Minute});e==nil{t.Fatal("typed nil accepted")}
 if _,e:=NewAuthenticatedServiceContext(config.Config{},OrderDependencies{},nil,nil);e!=auth.ErrConfig{t.Fatal("auth dependencies")}
}
'''

class CachedTemplateSmoke(unittest.TestCase):
    """One isolated compile graph, independently named P1 Go test subtests."""
    def run_cmd(self, argv, cwd, timeout=240, allow_missing=False):
        try:
            p = subprocess.run([str(x) for x in argv], cwd=cwd, env=self.env,
                               capture_output=True, text=True, timeout=timeout)
        except FileNotFoundError as e:
            self.skipTest('required tool missing; no installation: ' + str(e))
        except subprocess.TimeoutExpired as e:
            self.fail(f'tool timeout, not a passing/skip result: {e.cmd}')
        if p.returncode and allow_missing and any(s in p.stderr for s in (
                'module lookup disabled by GOPROXY=off', 'requires go >=',
                'cannot find module', 'missing go.sum entry')):
            self.skipTest('offline dependency/toolchain cache incomplete: ' + p.stderr[-2000:])
        self.assertEqual(p.returncode, 0, f'command {argv}\n{p.stdout}\n{p.stderr}')
        return p.stdout

    def generate(self, project, home, kind, spec, output, planpath):
        argv = [sys.executable, '-B', ROOT / 'scripts/go_frame.py']
        planned = json.loads(self.run_cmd(argv + ['plan', '--project', project,
            '--kind', kind, '--spec', spec, '--output', output,
            '--template-home', home, '--plan-file', planpath], project))
        plan = planned['plan']
        # Explicit authorization applies ONLY to this test's TemporaryDirectory.
        self.assertTrue(project.is_relative_to(self.base))
        self.assertEqual(sha((ROOT / 'scripts/go_frame.py').read_bytes()),
                         sha(self.source['scripts/go_frame.py']))
        applied = json.loads(self.run_cmd(argv + ['apply', '--plan', planpath,
                                                   '--confirm', plan['plan_id']], project))
        self.assertTrue(applied['written'], applied)
        print('GENERATION', kind, 'plan_id=' + plan['plan_id'], 'files=' + str(len(applied['written'])))

    def go_tests(self, project):
        argv = ['go', 'test', '-mod=readonly', '-json', '-count=1', '-race', './...']
        try:
            result = subprocess.run(argv, cwd=project, env=self.env, capture_output=True,
                                    text=True, timeout=600)
        except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
            self.fail(f'real race test could not complete (not a pass): {exc}')
        events = [json.loads(line) for line in result.stdout.splitlines() if line.startswith('{')]
        passed = [e for e in events if e.get('Action') == 'pass' and e.get('Test')]
        packages = [e['Package'] for e in events if e.get('Action') == 'pass' and not e.get('Test')]
        failed = [e for e in events if e.get('Action') == 'fail' and e.get('Test')]
        build_failed = {e.get('ImportPath') for e in events if e.get('Action') == 'build-fail'}
        compiled = {e['Package'] for e in events
                    if e.get('Action') in ('pass', 'skip', 'fail') and not e.get('Test')
                    and e.get('Package') not in build_failed
                    and e.get('FailedBuild') is None}
        no_tests = {e['Package'] for e in events if e.get('Action') == 'skip' and not e.get('Test')}
        top = sum('/' not in e['Test'] for e in passed)
        print(f'EVIDENCE current-template-snapshot: compiled_packages={len(compiled)} tested_packages={len(packages)} '
              f'passed_top_tests={top} passed_subtests={len(passed)-top} '
              f'failed_test_events={len(failed)} race=True exit_code={result.returncode}')
        print('  COMPILE ONLY (no tests):', ', '.join(sorted(no_tests)))
        for e in passed:
            print('  PASS', e['Package'], e['Test'])
        for e in failed:
            print('  FAIL', e['Package'], e['Test'])
        self.assertEqual(result.returncode, 0, f'command {argv}\n{result.stdout}\n{result.stderr}')
        return events

    def test_real_cached_templates_and_seven_p1(self):
        if os.environ.get('GO_FRAME_TEMPLATE_SMOKE') != '1':
            self.skipTest('opt in with GO_FRAME_TEMPLATE_SMOKE=1; real cached Go dependencies, temporary-only writes')
        for tool in ('go', 'goctl'):
            if not shutil.which(tool):
                self.skipTest('required installed tool missing: ' + tool + '; no downloads/fake fallback')
        self.source = capture()
        with tempfile.TemporaryDirectory(prefix='go-frame-templates-') as tmp:
            self.base = Path(tmp).resolve()
            self.env = os.environ.copy()
            self.env.update(GOPROXY='off', GOSUMDB='off', GOTOOLCHAIN='local', GOWORK='off',
                            GOENV='off', GOFLAGS='-mod=readonly', PYTHONDONTWRITEBYTECODE='1')
            cache = Path(self.run_cmd(['go', 'env', 'GOMODCACHE'], self.base).strip())
            for dep, version in DEPS.items():
                if not (cache / (dep + '@' + version) / 'go.mod').is_file():
                    self.skipTest(f'cached module missing: {dep}@{version}; no downloads/stubs')
            local = self.run_cmd(['go', 'version'], self.base)
            print('TOOLCHAIN', local.strip())
            self.assertIn('1.10.1', self.run_cmd(['goctl', '--version'], self.base))
            home = self.base / 'template-home'
            home.mkdir()
            # Extract validated regular template files, no tar symlinks/traversal.
            with tarfile.open(ROOT / 'doc/1.10.1.tar.gz', 'r:gz') as tar:
                for member in tar.getmembers():
                    parts = Path(member.name).parts
                    if parts and parts[-1].startswith('._'):
                        counterpart = '/'.join((*parts[:-1], parts[-1][2:]))
                        self.assertIn(counterpart, {m.name.rstrip('/') for m in tar.getmembers()})
                        self.assertEqual(tar.extractfile(member).read(4), b'\x00\x05\x16\x07')
                        continue
                    self.assertTrue(parts and parts[0] == '1.10.1' and '..' not in parts)
                    if member.isdir():
                        continue
                    self.assertTrue(member.isfile())
                    path = home.joinpath(*parts[1:])
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(tar.extractfile(member).read())
            project = self.base / 'project'
            project.mkdir()
            version = re.search(r'go(\d+\.\d+\.\d+)', local)[1]
            put(project, 'go.mod', f'module {MODULE}\ngo {version}\nrequire (\n' +
                ''.join(f' {dep} {ver}\n' for dep, ver in DEPS.items()) + ')\n')
            # Seed only real cached lock lines; tidy below initializes THIS temp
            # module, never any real project and never substitutes private modules.
            sums = set()
            for dep, ver in DEPS.items():
                lock = cache / (dep + '@' + ver) / 'go.sum'
                if lock.is_file():
                    sums.update(lock.read_text().splitlines())
            put(project, 'go.sum', '\n'.join(sorted(sums)) + '\n')
            put(project, 'fixture.api', API)
            put(project, 'fixture.sql', DDL)
            self.generate(project, home, 'api', 'fixture.api', '.', self.base / 'api-plan.json')
            self.generate(project, home, 'model-ddl', 'fixture.sql', 'model', self.base / 'model-plan.json')
            # Assert the ACTUAL unsigned generator output, not a replacement struct.
            for table, entity in (('xxx', 'Xxx'), ('account', 'Account')):
                code = (project / f'model/{table}_model_gen.go').read_text()
                self.assertRegex(code, r'\bId\s+uint64\s+`db:"id"`')
                print(f'UNSIGNED GENERATED {entity}.Id=uint64 source=model/{table}_model_gen.go')
            # Preserve generation proof before approved temp-only increments.
            generated = {str(p.relative_to(project)): sha(p.read_bytes()) for p in project.rglob('*.go')}
            put(self.base, 'generated-sha256.json', json.dumps(generated, indent=2))
            for n, data in self.source.items():
                if n.endswith('.md'):
                    p = self.base / 'source-snapshot' / n
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_bytes(data)
            self.materialize(project)
            for path, digest in generated.items():
                if path.endswith('_gen.go'):
                    self.assertEqual(sha((project / path).read_bytes()), digest,
                                     'generated source rewrite forbidden: ' + path)
            self.env['GOFLAGS'] = ''  # Explicit approved temp-only offline tidy.
            self.run_cmd(['go', 'mod', 'tidy'], project, allow_missing=True)
            self.env['GOFLAGS'] = '-mod=readonly'
            mvs = json.loads(self.run_cmd(['go', 'mod', 'edit', '-json'], project))
            self.assertFalse(mvs.get('Replace'), 'replace modules forbidden')
            selected = self.run_cmd(['go', 'list', '-m', 'all'], project)
            for dep, ver in DEPS.items():
                self.assertIn(dep + ' ' + ver, selected.splitlines())
            print('ACTUAL MVS', json.dumps(DEPS, sort_keys=True))
            put(self.base, 'actual-mvs.txt', selected)
            # Executed blocks must be byte-identical except module placeholder;
            # no formatting, repairs, or alternate source variants are applied.
            targets = {'lib/redis/redis.go': ('redis', 'func New(conf'),
                       'auth/auth.go': ('jwt', 'func (a *Service) Issue'),
                       'model/xxx_model.go': ('model', 'type XxxModel interface'),
                       'model/account_model.go': ('model', 'type AccountModel interface'),
                       'internal/handler/get_xxx_handler.go': ('handler', 'func GetXxxHandler'),
                       'internal/logic/get_xxx_logic.go': ('handler', 'type GetXxxLogic struct'),
                       'internal/logic/create_xxx_logic.go': ('handler', 'func (l *CreateXxxLogic)'),
                       'roles/rpclogic/method.go': ('handler', 'func (l *GetXxxRpcLogic)')}
            for path, (name, marker) in targets.items():
                self.assertEqual((project / path).read_bytes(), block(self.source, name, marker).encode())
            manifest = {'source_sha256': {n: sha(data) for n, data in self.source.items()},
                        'generated_sha256': generated,
                        'executed_sha256': {str(p.relative_to(project)): sha(p.read_bytes())
                                            for p in project.rglob('*.go')},
                        'scope': 'single current-template snapshot; real BIGINT UNSIGNED generated uint64; unchanged int64 DTO; 1/MaxInt64 accepted, MaxInt64+1/0 fixed Internal; no source repairs',
                        'unsigned_bounded_dto': {'ddl_sha256': sha(DDL.encode()),
                            'generated_id': 'uint64', 'confirmed_dto_id': 'int64',
                            'boundaries': ['1', 'MaxInt64', 'MaxInt64+1', '0'],
                            'generated_rewritten': False}}
            put(self.base, 'snapshot-manifest.json', json.dumps(manifest, indent=2))
            print('SOURCE SNAPSHOT SHA256', sha(json.dumps(manifest['source_sha256'], sort_keys=True).encode()))
            print('CURRENT EXTRACTED BLOCKS SHA256', json.dumps({p: manifest['executed_sha256'][p] for p in targets}, sort_keys=True))
            print('UNSIGNED BOUNDED DTO EVIDENCE', json.dumps(manifest['unsigned_bounded_dto'], sort_keys=True))
            print('EXECUTED SNAPSHOT SHA256', sha(json.dumps(manifest['executed_sha256'], sort_keys=True).encode()))
            self.assertEqual(capture(), self.source, 'repository source changed before execution; rerun with a fresh snapshot')
            try:
                events = self.go_tests(project)
                self.assert_p1(events)
            finally:
                for p, digest in manifest['executed_sha256'].items():
                    self.assertEqual(sha((project / p).read_bytes()), digest, 'fixture drift: ' + p)
                self.assertEqual(capture(), self.source, 'repository source changed during regression; rerun with a fresh snapshot')

    def assert_p1(self, events):
        passed = {e.get('Test') for e in events if e.get('Action') == 'pass'}
        gates = {
            'P1-01': ('TestCreateXxxLogic_CreateXxx',),
            'P1-02': ('TestCreateXxxHandler_Component', 'TestGetXxxHandlerUnsignedBoundedDTO'),
            'P1-03': ('TestRESTAndAuthReject', 'TestBoundaryMappings'),
            'P1-04': ('TestUnaryCodeError', 'TestGetXxxRPCUnsignedBoundedDTO'),
            'P1-05': ('TestGetOrderLogic_CacheAside',),
            'P1-06': ('TestTransferActualMethod', 'TestModelGuardsAndDriverClassification'),
            'P1-07': ('TestRedisSceneBoundaries', 'TestNativeOptionsClone',
                      'TestAuthIdentityAndFailClosed', 'TestAuthSuccessExitCancellation',
                      'TestAuthMiddlewareNextCancellation', 'TestServiceTypedNilGuards'),
        }
        for name in ('TestGetXxxHandlerUnsignedBoundedDTO', 'TestGetXxxRPCUnsignedBoundedDTO'):
            for boundary in ('one', 'max-int64', 'max-int64-plus-one', 'zero'):
                self.assertIn(name + '/' + boundary, passed, 'missing actual unsigned DTO boundary')
        for gate, names in gates.items():
            for name in names:
                with self.subTest(gate=gate, actual_go_test=name):
                    self.assertIn(name, passed)

    def materialize(self, project):
        s = self.source
        configs = [code.replace('<module>', MODULE) for lang, _, code in
                   fences(s['templates/config.md'].decode()) if lang == 'go']
        for path, code in zip(('internal/config/config.go', 'roles/rpcconfig/config.go',
                               'roles/lightconfig/config.go'), configs):
            put(project, path, code)
        put(project, 'consts/redis.go', block(s, 'redis', 'package consts'))
        put(project, 'lib/redis/redis.go', block(s, 'redis', 'func New(conf'))
        put(project, 'auth/auth.go', block(s, 'jwt', 'func (a *Service) Issue'))
        put(project, 'model/xxx_model.go', block(s, 'model', 'type XxxModel interface'))
        put(project, 'model/account_model.go', block(s, 'model', 'type AccountModel interface'))
        put(project, 'internal/svc/service_context.go', block(s, 'svc-context', 'type ServiceContext struct'))
        put(project, 'internal/svc/authenticated.go', 'package svc\nimport ("example.com/app/auth";"example.com/app/internal/config")\n' +
            block(s, 'svc-context', 'func NewAuthenticatedServiceContext'))
        for path, marker in (('errors', 'package types'), ('rest', 'type RequestParseError'),
                             ('newerrors', 'func ToREST'), ('rpc', 'func UnaryCodeError'), ('torpc', 'func ToRPC')):
            directory = 'internal/types' if path == 'errors' else 'internal/erroradapter'
            put(project, f'{directory}/{path}.go', block(s, 'errors', marker))
        put(project, 'internal/logic/get_xxx_logic.go', block(s, 'handler', 'type GetXxxLogic struct'))
        for stem, marker, method in (('create_xxx', 'func (l *CreateXxxLogic)', 'CreateXxx'),
                                     ('get_order', 'func (l *GetOrderLogic)', 'GetOrder')):
            generated = project / f'internal/logic/{stem}_logic.go'
            original = generated.read_text()
            signature = f'func (l *{method}Logic) {method}('
            self.assertEqual(original.count(signature), 1, 'generated Logic signature drift')
            prefix = original.split(signature)[0]
            # Keep real generated declarations/constructor as a separate file;
            # incremental method blocks retain their own imports/package.
            prefix = re.sub(r'^\s*"example.com/app/internal/types"\n', '', prefix, flags=re.M)
            put(project, f'internal/logic/{stem}_skeleton.go', prefix)
            put(project, f'internal/logic/{stem}_logic.go', block(s, 'handler', marker))
        put(project, 'internal/handler/get_xxx_handler.go', block(s, 'handler', 'func GetXxxHandler'))
        # Same generated Handler chain for Create, with only the explicitly
        # allowed Parse/error boundary increments. No fake Handler business.
        handler = project / 'internal/handler/create_xxx_handler.go'
        text = handler.read_text()
        text = adapt_generated_handler(text, '"github.com/zeromicro/go-zero/rest/httpx"',
                            '"github.com/zeromicro/go-zero/rest/httpx"\n"example.com/app/internal/erroradapter"')
        # Exact generator shape guards prevent silent partial adaptation.
        text = adapt_generated_handler(text, 'if err := httpx.Parse(r, &req); err != nil {\n\t\t\thttpx.ErrorCtx(r.Context(), w, err)',
                            'if err := httpx.Parse(r, &req); err != nil {\n\t\t\thttpx.ErrorCtx(r.Context(), w, &erroradapter.RequestParseError{Err: err})')
        text = adapt_generated_handler(text, 'httpx.ErrorCtx(r.Context(), w, err)', 'httpx.ErrorCtx(r.Context(), w, erroradapter.ToREST(err))')
        put(project, 'internal/handler/create_xxx_handler.go', text)
        # RPC config has its own package; messages/constructor are fixture-only
        # types, not generated production protobuf or transport evidence.
        put(project, 'pb/fixture_types.go', '// Fixture-only types. NOT generated protobuf.\npackage pb\ntype GetXxxRequest struct{Key string}\ntype GetXxxResponse struct{Id int64}\n')
        rpc = block(s, 'handler', 'func (l *GetXxxRpcLogic)')
        put(project, 'roles/rpclogic/method.go', rpc)
        put(project, 'roles/rpclogic/fixture_types.go', '// Fixture-only Logic carrier, not a generated RPC service.\npackage logic\nimport("context";"example.com/app/internal/svc";"github.com/zeromicro/go-zero/core/logx")\ntype GetXxxRpcLogic struct{logx.Logger;ctx context.Context;svcCtx *svc.ServiceContext}\n')
        # The generated main uses a one-argument svc constructor. Replace only
        # in temp: compile real template configuration/startup increments with
        # explicit fixture-only function parameters, never start a server.
        mains = list(project.glob('*.go'))
        for main in mains:
            main.unlink()
        load = block(s, 'etc-yaml', 'func loadConfig')
        put(project, 'fixture_main.go', '// Fixture-only startup carrier: no server or external connection is started.\npackage main\nimport("errors";"strings";"time";"example.com/app/internal/config";"example.com/app/internal/svc";projectredis "example.com/app/lib/redis";"github.com/zeromicro/go-zero/core/conf";"github.com/zeromicro/go-zero/core/logx")\n' + load +
            '\nfunc fixtureAssemble(c config.Config, limits projectredis.Limits, source svc.OrderSource, orderTTL time.Duration) error {\n' +
            block(s, 'svc-context', 'cacheClient, err :=') + '\n_ = svcCtx\nreturn nil\n}\nfunc main(){}\n')
        for path, marker in (
            ('internal/logic/create_test.go', 'func TestCreateXxxLogic_CreateXxx'),
            ('internal/logic/order_test.go', 'func TestGetOrderLogic_CacheAside'),
            ('internal/handler/component_test.go', 'func TestCreateXxxHandler_Component'),
            ('internal/erroradapter/unary_test.go', 'func TestUnaryCodeError'),
            ('internal/erroradapter/boundary_test.go', 'func TestBoundaryMappings')):
            put(project, path, block(s, 'testing', marker))
        put(project, 'internal/handler/unsigned_test.go', REST_UNSIGNED_TEST)
        put(project, 'roles/rpclogic/unsigned_test.go', RPC_UNSIGNED_TEST)
        put(project, 'model/boundary_test.go', MODEL_TEST)
        put(project, 'auth/auth_test.go', AUTH_TEST)
        put(project, 'auth/cancel_test.go', AUTH_CANCEL_TEST)
        put(project, 'lib/redis/scene_test.go', REDIS_TEST)
        put(project, 'lib/redis/options_test.go', REDIS_OPTIONS_TEST)
        put(project, 'internal/svc/dependencies_test.go', CONFIG_TEST)

if __name__ == '__main__':
    unittest.main(verbosity=2)

