let age:int = 20
let active:bool = true
let name:string = "Ali"
print(age >= 18)
print(active)
print(name)
print(10 + 20 * 3)

let x = 10
func f() = {
    let x = 20
    print(x)
}
f()
print(x)

if x > 10 then {
    print("large")
} else {
    print("small")
}
x = 0
while x < 10 do {
    x = x + 1
}
print(x)

func add(a:int, b:int):int = {
    return a + b
}
func fact(n:int):int = {
    if n == 0 then {
        return 1
    } else {
        return n * fact(n - 1)
    }
}
print(add(10, 20))
print(fact(5))

let double = lambda (n:int) -> n * 2
print(double(5))
let numbers = [1, 2, 3, 4]
let doubled =
    map(lambda (n:int) -> n * 2, numbers)
print(doubled)

func makeAdder(x:int) = {
    return lambda (y:int) -> x + y
}
let addFive = makeAdder(5)
print(addFive(3))

let a = 10
let b = ref a
b := 20
print(a)

for i in range(0, 5) {
    print(i)
}
print(false and (10 / 0 == 1))

class Point {
    let x:int
    let y:int
    func init(a:int, b:int) = {
        this.x = a
        this.y = b
    }
    func move(dx:int, dy:int) = {
        this.x = this.x + dx
        this.y = this.y + dy
    }
}
let p = new Point(2, 3)
p.move(1, 1)
print(p.x)
print(p.y)

class Animal {
    func speak() = {
        print("...")
    }
}
class Dog extends Animal {
    func speak() = {
        print("Woof")
    }
}
let animal:Animal = new Dog()
animal.speak()

func riskyOperation() = {
    throw "invalid value"
}
try {
    riskyOperation()
} catch e {
    print(e)
}
