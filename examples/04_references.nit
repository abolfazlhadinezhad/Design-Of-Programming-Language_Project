let a = 10
let b = ref a
b := 20
print(a)

let alias = b
alias := 30
print(a)

let copy = a
b := 40
print(a)
print(copy)

let read:fn()->int = lambda () -> 0
func makeLocation():ref[int] = {
    let local = 5
    read = lambda () -> local
    return ref local
}

let saved = makeLocation()
saved := 99
print(read())
