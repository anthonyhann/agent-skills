<?php
/**
 * {TestName} - {描述} API HTTP 测试（接口级）
 *
 * API HTTP 测试模板（占位符通用版）：
 * - 继承项目 API 测试基类 {APIBaseClass}（如 Tests\API\APITestCase）
 * - HTTP 请求走完整 Controller 链路：init → initAccount → checkLogin → Action → result
 * - 认证方式按项目基类提供的方法（如 setupTokenCache）
 *
 * 占位符来源：源码推导类见 SKILL.md「占位符填充规则」；
 * 业务数值类（{success_errno}/{unauthorized_errno}/{param_error_errno}/{mock_tag}）取自项目测试知识包（.knowledge/tests/）。
 *
 * @author  {author}
 */
namespace Tests\API\{Module};

class {TestName} extends {APIBaseClass}
{
    /**
     * @dataProvider {method}Scenarios
     */
    public function test{Method}(
        string  $name,
        array   $dataOverrides,      // 主数据实体覆盖
        array   $configOverrides,    // 配置类数据覆盖
        array   $externalConfig,     // 外部依赖配置（如 mock 通道）
        int     $expectedErrno,
        ?string $expectedMessage,
        bool    $skipAuth
    ): void {
        // 1. 构建数据（按项目知识包 data 分组的实体清单选步骤）
        $builder = $this->scenarioBuilder
            ->with{EntityA}()
            ->with{EntityB}()
            ;

        foreach ($externalConfig as $ec) {
            $builder->with{ExternalEntity}($ec['tag'], $ec['overrides'] ?? []);
        }

        $skipMain = !empty($dataOverrides['_skip']);
        if (!$skipMain) {
            $builder->with{MainEntity}($dataOverrides);
        }

        $this->scenario = $builder->build();

        // 2. API 认证：写入认证缓存（方法名按项目基类）
        if (!$skipAuth) {
            $this->setupTokenCache($this->scenario);
        }

        // 3. 发送 HTTP 请求（未登录场景用无凭证请求）
        $mainId = $skipMain ? 0 : $this->scenario->{mainEntityId};
        if ($skipAuth) {
            $response = $this->http->post('/{controller}/{action}', ['id' => $mainId], [], []);
        } else {
            $response = $this->authPost('/{controller}/{action}', ['id' => $mainId]);
        }

        // 4. 验证响应（使用项目断言方法，errno 约定取自知识包）
        $this->assertResponseErrno($response, $expectedErrno, $name);

        if ($expectedMessage !== null) {
            $this->assertStringContainsString($expectedMessage, $response->getMessage(),
                "[{$name}] message should contain: {$expectedMessage}");
        }
    }

    /**
     * 场景枚举（必备三场景：正常 / 未登录 / 参数校验，见 references/php/api.md）
     */
    public static function {method}Scenarios(): array
    {
        return [
            'API-正常操作' => [
                'name'            => 'API-正常操作',
                'dataOverrides'   => [/* 主数据字段 */],
                'configOverrides' => [/* 开关配置 */],
                'externalConfig'  => [['tag' => '{mock_tag}']],
                'expectedErrno'   => {success_errno},       // 成功码（知识包约定）
                'expectedMessage' => null,
                'skipAuth'        => false,
            ],
            'API-未登录拒绝' => [
                'name'            => 'API-未登录拒绝',
                'dataOverrides'   => [/* 主数据字段 */],
                'configOverrides' => [],
                'externalConfig'  => [['tag' => '{mock_tag}']],
                'expectedErrno'   => {unauthorized_errno},  // 未登录码（知识包约定）
                'expectedMessage' => null,
                'skipAuth'        => true,
            ],
            'API-参数为空' => [
                'name'            => 'API-参数为空',
                'dataOverrides'   => ['_skip' => true],
                'configOverrides' => [],
                'externalConfig'  => [['tag' => '{mock_tag}']],
                'expectedErrno'   => {param_error_errno},   // 参数错误码（知识包约定）
                'expectedMessage' => null,
                'skipAuth'        => false,
            ],
        ];
    }
}
