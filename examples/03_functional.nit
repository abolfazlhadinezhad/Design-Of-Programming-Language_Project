func apply(f:fn(int)->int, value:int):int = {
    return f(value)
}

func makeAdder(x:int) = {
    return lambda (y:int) -> x + y
}

let double = lambda (x:int) -> x * 2
let addTwo = makeAdder(2)
let addTen = makeAdder(10)
let numbers = [1, 2, 3, 4]
let doubled =
    map(lambda (x:int) -> x * 2, numbers)

print(double(5))
print(apply(double, 4))
print(addTwo(3))
print(addTen(3))
print(doubled)
print(map(lambda (x:int) -> x + 1, []))
