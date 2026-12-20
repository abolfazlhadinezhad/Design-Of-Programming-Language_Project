let a = 10
let x = lazy(a * 2)
print(a)
a = 20
print(force(x))
a = 30
print(force(x))
print(a)
let unused = lazy(10 / 0)
print("Done")