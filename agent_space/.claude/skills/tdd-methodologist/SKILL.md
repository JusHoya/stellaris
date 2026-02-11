---
name: tdd-methodologist
description: "Apply test-driven development with Red-Green-Refactor methodology. Use when writing tests before implementation."
---

# TDD Methodologist

Test-Driven Development methodology and practices.

## Red-Green-Refactor Cycle

### RED: Write Failing Test
```python
def test_should_describe_behavior():
    # Arrange
    input_data = create_test_data()

    # Act
    result = function_under_test(input_data)

    # Assert
    assert result == expected_value
```

### GREEN: Make It Pass
- Write minimal code to pass
- Don't over-engineer
- Run test to confirm

### REFACTOR: Clean Up
- Improve code quality
- Remove duplication
- All tests must still pass

## Test Structure

### Arrange-Act-Assert
```python
def test_user_creation():
    # Arrange - setup
    user_data = {"name": "Test", "email": "test@test.com"}

    # Act - execute
    user = create_user(user_data)

    # Assert - verify
    assert user.name == "Test"
```

### Given-When-Then (BDD)
```python
def test_order_total():
    # Given: Cart with items
    cart = Cart()
    cart.add(Item(price=10))

    # When: Calculate total
    total = cart.calculate_total()

    # Then: Sum is correct
    assert total == 10
```

## Boundary Testing

Always test:
- Happy path (normal case)
- Edge cases (empty, zero, negative, max)
- Error cases (invalid input)
- Boundary values (off-by-one)

## Test Isolation

- Each test independent
- No shared mutable state
- Use fixtures/factories
- Mock external dependencies

## Seeded Randomness

```python
import numpy as np

def test_stochastic_function():
    np.random.seed(42)  # ALWAYS seed
    result = stochastic_function()
    assert result == expected_deterministic_value
```
