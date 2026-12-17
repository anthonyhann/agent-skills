// unit-test-gen fallback mock 模板
// 当 mockery 自动生成失败时，退回手写 mock struct
// 替换规则：{InterfaceName} → 实际接口名，{MethodName} → 方法名，args/returns → 实际签名

package mocks

import "github.com/stretchr/testify/mock"

type Mock{InterfaceName} struct {
	mock.Mock
}

func (m *Mock{InterfaceName}) {MethodName}(args...) (returns...) {
	ret := m.Called(args...)
	return ret.Error(0)
}
