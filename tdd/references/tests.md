# 好测试与坏测试

## 好测试

**行为式（Integration-style）**：通过真实接口测试，不 mock 内部部件。

```typescript
// GOOD: 测试可观察的行为
test("user can checkout with valid cart", async () => {
  const cart = createCart();
  cart.add(product);
  const result = await checkout(cart, paymentMethod);
  expect(result.status).toBe("confirmed");
});
```

Go 风味等价物：

```go
// GOOD: 通过公共方法验证行为
func TestCheckoutWithValidCart(t *testing.T) {
    cart := NewCart()
    cart.Add(product)
    result := Checkout(cart, paymentMethod)
    assert.Equal(t, StatusConfirmed, result.Status)
}
```

特征：

- 测用户/调用方关心的行为
- 只用公共 API
- 扛得住内部重构
- 描述 WHAT，不描述 HOW
- 每个测试一个逻辑断言

## 坏测试

**实现细节测试**：与内部结构耦合。

```typescript
// BAD: 测试实现细节
test("checkout calls paymentService.process", async () => {
  const mockPayment = jest.mock(paymentService);
  await checkout(cart, payment);
  expect(mockPayment.process).toHaveBeenCalledWith(cart.total);
});
```

红旗信号：

- mock 内部协作者
- 测试私有方法
- 断言调用次数/顺序
- 重构后行为没变但测试挂了
- 测试名描述 HOW 而不是 WHAT
- 绕过接口用外部手段验证

```typescript
// BAD: 绕过接口验证
test("createUser saves to database", async () => {
  await createUser({ name: "Alice" });
  const row = await db.query("SELECT * FROM users WHERE name = ?", ["Alice"]);
  expect(row).toBeDefined();
});

// GOOD: 通过接口验证
test("createUser makes user retrievable", async () => {
  const user = await createUser({ name: "Alice" });
  const retrieved = await getUser(user.id);
  expect(retrieved.name).toBe("Alice");
});
```

**同义反复测试**：期望值复述了实现，测试构造上必然通过。

```typescript
// BAD: 期望值用代码自己的方式重算
test("calculateTotal sums line items", () => {
  const items = [{ price: 10 }, { price: 5 }];
  const expected = items.reduce((sum, i) => sum + i.price, 0);
  expect(calculateTotal(items)).toBe(expected);
});

// GOOD: 期望值是独立的已知字面量
test("calculateTotal sums line items", () => {
  expect(calculateTotal([{ price: 10 }, { price: 5 }])).toBe(15);
});
```

PHP 风味等价物：

```php
// BAD: 期望值与实现同源
public function testCalcTotal(): void {
    $items = [['price' => 10], ['price' => 5]];
    $expected = array_sum(array_column($items, 'price'));
    $this->assertSame($expected, $this->order->calcTotal($items));
}

// GOOD: 独立手算的已知值
public function testCalcTotal(): void {
    $this->assertSame(15, $this->order->calcTotal([['price' => 10], ['price' => 5]]));
}

