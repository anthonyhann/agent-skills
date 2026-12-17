/**
 * 写操作用例模板（四层断言：接口 → 响应字段 → DB → 页面）
 *
 * 用前改 4 处：
 *   1. SAVE_CMD / DELETE_CMD / LIST_CMD：被测模块的全量覆盖类写命令
 *   2. RES_ID / ENV：**必须挑一份不影响基线的隔离对象**（种子里的空组合最理想）
 *   3. 断言里的表名与字段名
 *   4. afterEach 的复原值（改到 prod 数据时必须还原成种子值）
 *
 * 选型原则：挑**完全可逆**的写操作做样板 —— 白名单、标签、分组、开关。
 *           发版 / 删密钥 / 删应用这类不可逆操作不要放进常规回归。
 */
import {expect, test} from '../fixtures/db.js'

const RES_ID = 2
const ENV = 'test'
const VALUE_A = '203.0.113.13'
const VALUE_B = '203.0.113.14'

test.describe('@write 写操作', () => {
  /* ⚠️ 必须文件内串行：这组用例共用同一份数据（beforeEach 清空 / afterEach 复原），
   *    fullyParallel 下并发执行会两个写事务争同一批行锁，实测直接 Deadlock 1213。
   *    mode:'default' 让本组用例在同一个 worker 里按序跑，文件之间仍可并行。 */
  test.describe.configure({mode: 'default'})

  test.beforeEach(async ({api}) => {
    await api.call('app', 'save_x_list', {res_id: RES_ID, env: ENV, list: ''})
  })

  test.afterEach(async ({api}) => {
    /* 无论成败都回到基线，避免脏数据污染后续用例与种子一致性 */
    await api.call('app', 'save_x_list', {res_id: RES_ID, env: ENV, list: ''})
  })

  test('保存后数据真实落库（含归一化）', async ({api, db}) => {
    /* ① 接口层 */
    await api.call('app', 'save_x_list', {res_id: RES_ID, env: ENV, list: VALUE_A})

    /* ② 响应层：列表接口回读，字段符合预期（顺带验证写后读一致） */
    const list = await api.call('app', 'get_x_list', {res_id: RES_ID})
    expect(JSON.stringify(list)).toContain(VALUE_A)

    /* ③ DB 层：确认真的写进去了，且服务端做了归一化（如补 /32） */
    const row = await db.one('select x_value from x_table where res_id = ? and env = ?', [RES_ID, ENV])
    expect(row?.x_value).toBe(`${VALUE_A}/32`)

    /* ④ 页面层：重新进页面能看到 */
    // await page.goto(`/resource/detail?id=${RES_ID}`)
    // await expect(page.getByText(VALUE_A)).toBeVisible()
  })

  test('重复提交不产生重复行（幂等）', async ({api, db}) => {
    await api.call('app', 'save_x_list', {res_id: RES_ID, env: ENV, list: VALUE_A})
    await api.call('app', 'save_x_list', {res_id: RES_ID, env: ENV, list: VALUE_A})
    const n = await db.count('x_table', 'res_id = ? and env = ?', [RES_ID, ENV])
    expect(n).toBe(1)
  })

  test('全量覆盖：未列出的旧值被删除', async ({api, db}) => {
    await api.call('app', 'save_x_list', {res_id: RES_ID, env: ENV, list: VALUE_A})
    await api.call('app', 'save_x_list', {res_id: RES_ID, env: ENV, list: VALUE_B})
    const gone = await db.one('select 1 as hit from x_table where res_id = ? and x_value like ?', [
      RES_ID,
      `${VALUE_A}%`,
    ])
    expect(gone, '全量覆盖语义下旧值必须消失').toBeNull()
  })

  test('非法参数被接口拒绝且不落库', async ({api, db}) => {
    /* 关键：既要断言接口报错码，也要断言 DB 没被写脏 */
    const res = await api.raw('app', 'save_x_list', {res_id: RES_ID, env: ENV, list: 'not-a-valid-value'})
    expect(Number(res.body.code)).not.toBe(200)
    const n = await db.count('x_table', 'res_id = ? and env = ?', [RES_ID, ENV])
    expect(n, '参数校验失败不应落库').toBe(0)
  })
})
