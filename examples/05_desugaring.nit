for i in range(0, 5) {
    print(i)
}

print(false and (10 / 0 == 1))
print(1 < 2 and 3 == 3)

let total = 0
let output = ref total
for i in range(0, 3) {
    for j in range(0, 2) {
        output := total + i + j
    }
}
print(total)

for i in range(3, 3) {
    print("empty range body must not run")
}
