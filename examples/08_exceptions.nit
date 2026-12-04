func riskyOperation() = {
    throw "invalid value"
}

try {
    riskyOperation()
} catch e {
    print(e)
}
