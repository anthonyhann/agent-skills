// unit-test-gen 测试代码结构规范
// 本文件为模板参考，生成时按实际包名和函数名替换

package {pkg}_test // 黑盒测试，优先使用外部包

import (
	"context"
	"errors"
	"sync"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/mock"
	"github.com/stretchr/testify/require"
	"{module}/mocks"
)

// 正常场景：TestFuncName_场景描述
// ============================================================
func TestCreateOrder_Success(t *testing.T) {
	mockRepo := &mocks.MockOrderRepository{}
	mockRepo.On("Save", mock.AnythingOfType("Order")).Return(nil)
	svc := NewOrderService(mockRepo)
	err := svc.CreateOrder(context.Background(), OrderInput{UserID: 1, Items: []Item{{SKU: "A", Qty: 1}}})
	assert.NoError(t, err)
	mockRepo.AssertExpectations(t)
}

// ============================================================
// 边际场景 A-空值：TestFuncName_Nil描述
// ============================================================

func TestCreateOrder_NilUser(t *testing.T) {
	svc := NewOrderService(nil)
	err := svc.CreateOrder(context.Background(), OrderInput{UserID: 0})
	assert.ErrorIs(t, err, ErrInvalidUser)
}

// ============================================================
// 边际场景 C-并发：TestFuncName_Concurrent描述（需 -race 运行）
// ============================================================

func TestCreateOrder_ConcurrentSubmit(t *testing.T) {
	// setup
	mockRepo := &mocks.MockOrderRepository{}
	mockRepo.On("Save", mock.Anything).Return(nil)
	svc := NewOrderService(mockRepo)
	ctx := context.Background()
	input := OrderInput{UserID: 1, Items: []Item{{SKU: "A", Qty: 1}}}
	// go test -race ./... 验证无数据竞争
	var wg sync.WaitGroup
	for i := 0; i < 10; i++ {
		wg.Add(1)
		go func() { defer wg.Done(); _ = svc.CreateOrder(ctx, input) }()
	}
	wg.Wait()
	mockRepo.AssertExpectations(t)
}

// ============================================================
// 基准测试（G类性能边界场景）
// ============================================================

func BenchmarkCreateOrder_LargeBatch(b *testing.B) {
	mockRepo := &mocks.MockOrderRepository{}
	mockRepo.On("Save", mock.Anything).Return(nil)
	svc := NewOrderService(mockRepo)
	ctx := context.Background()
	largeBatchInput := OrderInput{UserID: 1, Items: make([]Item, 1000)}
	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		_ = svc.CreateOrder(ctx, largeBatchInput)
	}
}

// ============================================================
// Table-driven test（同函数多场景合并）
// ============================================================

func TestValidateOrder(t *testing.T) {
	tests := []struct {
		name    string
		input   OrderInput
		wantErr error
	}{
		{"空用户ID", OrderInput{UserID: 0}, ErrInvalidUser},
		{"正常下单", OrderInput{UserID: 1, Items: []Item{{SKU: "A", Qty: 1}}}, nil},
		{"负数数量-B越界", OrderInput{UserID: 1, Items: []Item{{SKU: "A", Qty: -1}}}, ErrInvalidQty},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			err := validateOrder(tt.input)
			assert.ErrorIs(t, err, tt.wantErr)
		})
	}
}
