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
