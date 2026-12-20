let calls = 0
func calculate(n:int):int = {
    calls = calls + 1
    return n * 2
}

let unused = lazy(10 / 0)
let delayed:lazy[int] = lazy(calculate(21))
print(calls)
print(force(delayed))
print(force(delayed))
print(calls)
