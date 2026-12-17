/**
 * 用例模板 —— 功能级 e2e 的标准骨架
 *
 * 核心范式：**三层断言**
 *   ① 接口层：code === 200，数据面正确
 *   ② 数据层：业务字段符合种子/预期
 *   ③ 页面层：元素真实渲染
 *
 * 先断接口再断页面，失败时能立刻区分「后端错」还是「前端渲染错」——
 * 这是功能级 e2e 与「只截图点一点」的本质差别。
 *
 * 复制本文件到 e2e/specs/ 改个名字，按业务替换内容。
 */
import {expect, test} from '../fixtures/api.js'

test.describe('业务模块名', () => {
  test('@smoke @regression 列表页渲染出预期的数据', async ({page, api}) => {
    /* ① 接口层：先确认数据面（失败时能区分是接口问题不是渲染问题） */
    const data = await api.call('app', 'get_app_list', {page: 1, page_size: 20})
    expect(data.total).toBeGreaterThanOrEqual(1)
    expect(data.list.length).toBeGreaterThan(0)

    /* ②③ 页面层：真实进入页面并断言渲染
     *
     * ⚠️ 定位优先 getByRole / getByLabel，其次稳定 id；
     * ⚠️ 桌面表格与移动卡片常常同时存在于 DOM（CSS 断点控制显隐），
     *    文本定位需限定容器（如 page.locator('table').getByText(...)），否则 strict 冲突。 */
    await page.goto('/apps')
    await expect(page.locator('table').getByText(data.list[0].app_name)).toBeVisible()
    await expect(page.getByRole('columnheader', {name: '应用名称'})).toBeVisible()
  })

  test('@regression 详情页按 id 正确加载', async ({page, api}) => {
    /* ① 接口层 */
    const detail = await api.call('app', 'get_app_detail', {app_id: 1})
    expect(detail.app_key).toBeTruthy()

    /* ②③ 页面层：URL 断言 + 关键字段渲染 */
    await page.goto('/apps/detail?id=1')
    await expect(page).toHaveURL(/\/apps\/detail\?id=1/)
    await expect(page.getByText(detail.app_key)).toBeVisible()
  })

  test('@regression 非法参数在本地被拦下，不发起请求', async ({page}) => {
    /* 号型/参数安全类用例：断言「不该发出的请求确实没发」，
     * 比只断言页面空态更强 —— 后者在「发了请求但恰好返回空」时也会通过。 */
    const leaked = []
    page.on('request', (req) => {
      if (req.url().includes('/get_app_detail')) leaked.push(req.url())
    })

    await page.goto('/apps/detail?id=abc')

    await expect(page.getByText('返回应用列表')).toBeVisible()
    expect(leaked, '非法 id 不应发起详情请求').toHaveLength(0)
  })

  test('@regression 受保护接口未带凭证时被拒绝', async ({api}) => {
    /* 鉴权守卫回归：不带 token 应失败，防止守卫被绕过 */
    const res = await api.raw('app', 'get_app_list', {}, {headers: {Authorization: ''}})
    expect(Number(res.body?.code)).not.toBe(200)
  })
})
