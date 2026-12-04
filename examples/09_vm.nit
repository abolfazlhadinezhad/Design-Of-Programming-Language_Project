let total = 0
for i in range(0, 5) {
    total = total + i
}
print(total)

let n = 3
while n > 0 do {
    print(n)
    n = n - 1
}

if total == 10 and true then {
    print("vm ready")
} else {
    print("unexpected")
}

{
    let total = "inner"
    print(total)
}
print(total)
print(false and (10 / 0 == 1))
