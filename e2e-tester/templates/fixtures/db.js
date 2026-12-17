/**
 * DB 断言 fixture（写操作用例专用，可选）
 *
 * 用途：功能级 e2e 的第四层断言 —— 接口返回 200 不等于数据落库了。
 *       写操作必须回到库里确认「该有的有、不该有的没有」。
 *
 * 安全设计（重要）：
 *   - 只允许 SELECT / SHOW / DESC / EXPLAIN，写 SQL 直接抛错（防呆，避免用例误改库）
 *   - 造数/清数一律走业务接口（api fixture），不走 SQL —— 这样才走真实校验与事务
 *   - 连接串走环境变量，密码绝不写死在代码里
 *
 * 用法：
 *   import {test, expect} from '../fixtures/db.js'   // 注意不是 @playwright/test
 *   test('...', async ({api, db}) => { ... })
 *
 * 依赖：npm i -D mysql2
 */

import {expect, test as base} from './api.js'
import mysql from 'mysql2/promise'

/** 正向白名单比“禁止部分写关键字”更稳：不在清单内的一律拒绝 */
const READ_ONLY = /^\s*(select|show|desc|describe|explain)\b/i

/** 环境分级守卫：DB 断言只允许在 test 库上跑，防止误连生产（E2E_DB_ENV 见 .env.example） */
function assertTestEnv() {
  const env = process.env.E2E_DB_ENV || 'test'
  if (env !== 'test') {
    throw new Error(`E2E_DB_ENV=${env}：DB 断言只允许在测试库上跑，已拒绝连接`)
  }
}

export const test = base.extend({
  /* Playwright 用首参数的解构模式声明 fixture 依赖，db 不依赖其它 fixture 故为空模式 */
  // eslint-disable-next-line no-empty-pattern
  db: async ({}, use) => {
    let conn = null

    const connect = async () => {
      if (conn) return conn
      assertTestEnv()
      conn = await mysql.createConnection({
        host: process.env.E2E_DB_HOST || '127.0.0.1',
        port: Number(process.env.E2E_DB_PORT) || 3306,
        user: process.env.E2E_DB_USER || 'root',
        password: process.env.E2E_DB_PASS || '',
        database: process.env.E2E_DB_NAME || '',
        charset: 'utf8mb4',
      })
      return conn
    }

    /** 多行查询 */
    const query = async (sql, params = []) => {
      if (!READ_ONLY.test(sql)) throw new Error(`db fixture 只允许只读查询，拒绝执行: ${sql.slice(0, 120)}`)
      const c = await connect()
      const [rows] = await c.execute(sql, params)
      return rows
    }

    /** 单行查询，无结果返回 null */
    const one = async (sql, params = []) => {
      const rows = await query(sql, params)
      return rows.length ? rows[0] : null
    }

    /** 计数快捷方法 */
    const count = async (table, where, params = []) => {
      const row = await one(`select count(*) as n from ${table} where ${where}`, params)
      return Number(row?.n) || 0
    }

    await use({query, one, count})

    if (conn) await conn.end()
  },
})

export {expect}
