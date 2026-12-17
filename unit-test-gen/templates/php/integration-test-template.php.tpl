<?php
/**
 * {TestName} - {描述}
 *
 * 集成测试模板（占位符通用版）：
 * - 继承项目集成测试基类 {IntegrationBaseClass}
 * - 使用项目场景构建器构建测试数据
 * - DataProvider 枚举正常 + 异常场景
 * - Mock 仅拦截第三方 API，不 mock 业务代码
 *
 * 占位符来源：源码推导类见 SKILL.md「占位符填充规则」；
 * 业务数值类（{mock_tag}/{param_error_errno} 等）取自项目测试知识包（.knowledge/tests/）。
 *
 * @author  {author}
 */
namespace Tests\Integration\{Module};

// 占位符来源：源码推导类见 SKILL.md「占位符填充规则」；
// 业务数值类（{mock_tag}/{param_error_errno} 等）取自项目测试知识包（.knowledge/tests/）。
// {IntegrationBaseClass}：项目集成测试基类（如 Tests\Integration\IntegrationTestCase），取自项目知识包 data 分组。

class {TestName} extends {IntegrationBaseClass}
{
    /**
     * @dataProvider {method}Scenarios
     */
    public function test{Method}(
        string  $name,
        array   $dataOverrides,      // 主数据实体覆盖（如订单字段）
        array   $configOverrides,    // 配置类数据覆盖（如开关设置）
        array   $externalConfig,     // 外部依赖配置（如物流/mock 通道）
        ?int    $expectedErrno
    ): void {
        // 1. 构建场景数据（链式构建，按项目知识包 data 分组的实体清单选步骤）
        $builder = $this->scenarioBuilder
            ->with{EntityA}()
            ->with{EntityB}()
            // ...按依赖顺序追加 with{Entity}()，未覆盖的场景数据可跳过对应步骤
            ;

        foreach ($externalConfig as $ec) {
            $builder->with{ExternalEntity}($ec['tag'], $ec['overrides'] ?? []);
        }

        $skipMain = !empty($dataOverrides['_skip']);
        if (!$skipMain) {
            $builder->with{MainEntity}($dataOverrides);
        }

        $this->scenario = $builder->build();

        // 2. 设置会话/上下文（按项目基类提供的方法）
        $this->setupSession($this->scenario);

        // 3. 实例化被测对象（上下文参数形态按项目知识包）
        $service = new \{ServiceClass}($this->scenario->toParams());

        // 4. 异常场景：精确匹配业务错误码
        if ($expectedErrno !== null) {
            $this->expectException(\Exception::class);
            $this->expectExceptionCode($expectedErrno);
            $service->{serviceMethod}($skipMain ? 0 : $this->scenario->{mainEntityId});
            return;
        }

        // 5. 正常场景：断言返回值（非业务异常容错策略按项目知识包 experience 分组）
        $result = $service->{serviceMethod}($this->scenario->{mainEntityId});
        $this->assertTrue((bool)$result, "[{$name}] should return truthy");
    }

    /**
     * 测试场景枚举
     */
    public static function {method}Scenarios(): array
    {
        return [
            '正常场景' => [
                'name'            => '正常场景',
                'dataOverrides'   => [/* 主数据字段 */],
                'configOverrides' => [/* 开关配置 */],
                'externalConfig'  => [['tag' => '{mock_tag}']],
                'expectedErrno'   => null, // null = 正常场景
            ],
            '异常-参数为空' => [
                'name'            => '异常-参数为空',
                'dataOverrides'   => ['_skip' => true],
                'configOverrides' => [],
                'externalConfig'  => [['tag' => '{mock_tag}']],
                'expectedErrno'   => {param_error_errno},
            ],
            // 更多场景：按 8 类边际场景枚举（references/common/edge-case-types.md）
        ];
    }
}
