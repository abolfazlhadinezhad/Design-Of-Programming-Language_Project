func add(a:int, b:int):int = {
    return a + b
}

func announce() = {
    print("functions are ready")
}

func fact(n:int):int = {
    if n == 0 then {
        return 1
    } else {
        return n * fact(n - 1)
    }
}

print(add(10, 20))
announce()
print(fact(5))
print(fact(0))
