let grandTotal = 0
for row in range(1, 4) {
    let column = 0
    while column < row do {
        grandTotal = grandTotal + row
        column = column + 1
    }
}

if grandTotal == 14 and true then {
    print(grandTotal)
} else {
    print(0)
}

{
    let grandTotal = "local"
    print(grandTotal)
}
print(grandTotal)
