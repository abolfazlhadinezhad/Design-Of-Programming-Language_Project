func makeAccumulator(start:int) = {
    let state = start
    let location = ref state
    func add(delta:int):int = {
        location := state + delta
        return state
    }
    return add
}

let accumulate = makeAccumulator(5)
print(map(lambda (n:int) -> accumulate(n), [1, 2, 3]))

class Operation {
    func run(n:int):int = {
        return n
    }
}

class StrictOperation extends Operation {
    func run(n:int):int = {
        if n < 0 then {
            throw "negative input"
        }
        return match n {
            0 -> 1
            _ -> n * 2
        }
    }
}

let operation:Operation = new StrictOperation()
let total = 0
let output = ref total
for i in range(0, 3) {
    output := total + operation.run(i)
}
print(total)

try {
    print(operation.run(0 - 1))
} catch error {
    print(error)
}

let label = lambda (n:int) -> match n {
    0 -> "zero"
    _ -> "positive"
}
print(map(label, [0, 2]))
