import unittest

from nitlang.errors import RuntimeError, TypeError
from tests.support import execute, prepare


ANIMALS = '''class Animal {
func speak() = { print("...") }
func call() = { this.speak() }
}
class Dog extends Animal {
func speak() = { print("Woof") }
}
'''


class InheritanceTests(unittest.TestCase):
    def test_pdf_parent_typed_variable_dispatches_to_actual_object(self):
        self.assertEqual(execute(ANIMALS + 'let animal:Animal = new Dog()\nanimal.speak()'), ['Woof'])

    def test_inherited_method_calls_overridden_method_dynamically(self):
        self.assertEqual(execute(ANIMALS + 'let animal:Animal = new Dog()\nanimal.call()'), ['Woof'])

    def test_multilevel_lookup_and_dynamic_dispatch_with_different_names(self):
        self.assertEqual(execute('''class Base {
func value():int = { return 3 }
func doubled():int = { return this.value() * 2 }
}
class Middle extends Base {}
class Leaf extends Middle { func value():int = { return 11 } }
let x:Base = new Leaf()
print(x.doubled())'''), ['22'])

    def test_inherited_initializer_and_fields_are_independent(self):
        self.assertEqual(execute('''class Base {
let n:int
func init(n:int) = { this.n = n }
func get():int = { return this.n }
}
class Derived extends Base {}
let a = new Derived(4)
let b = new Derived(9)
a.n = 7
print(a.get())
print(b.get())'''), ['7', '9'])

    def test_own_initializer_replaces_parent_and_can_initialize_inherited_fields(self):
        self.assertEqual(execute('''class Base {
let n:int
func init(n:int) = { print("parent")
this.n = n }
}
class Child extends Base {
let label:string
func init() = { this.n = 8
this.label = "child" }
}
let c = new Child()
print(c.n)
print(c.label)'''), ['8', 'child'])

    def test_own_initializer_does_not_silently_initialize_parent_fields(self):
        with self.assertRaisesRegex(RuntimeError, 'uninitialized'):
            execute('class A { let n:int\nfunc init() = { this.n = 1 } }\n'
                    'class B extends A { func init() = {} }\nprint(new B().n)')

    def test_subtyping_in_arguments_returns_and_lists(self):
        self.assertEqual(execute('''class A { func value():int = { return 1 } }
class B extends A { func value():int = { return 5 } }
class C extends A { func value():int = { return 9 } }
func choose(flag:bool):A = { if flag then { return new B() } else { return new C() } }
func read(a:A):int = { return a.value() }
let values:list[A] = [new B(), new C()]
print(map(lambda (a:A) -> a.value(), values))
print(read(choose(true)))'''), ['[5, 9]', '5'])

    def test_subtyping_in_field_assignment_and_inferred_return_join(self):
        self.assertEqual(execute('''class A { func value():int = { return 1 } }
class B extends A { func value():int = { return 6 } }
class Holder { let item:A }
func choose(flag:bool) = { if flag then { return new A() } else { return new B() } }
let h = new Holder()
h.item = new B()
print(h.item.value())
print(choose(false).value())'''), ['6', '6'])

    def test_reference_to_parent_typed_cell_can_store_child_object(self):
        self.assertEqual(execute(ANIMALS +
            'let a:Animal = new Animal()\nlet r:ref[Animal] = ref a\nr := new Dog()\na.speak()'), ['Woof'])

    def test_bound_parent_typed_method_retains_dynamic_receiver(self):
        self.assertEqual(execute(ANIMALS +
            'let a:Animal = new Dog()\nlet speak = a.speak\na = new Animal()\nspeak()'), ['Woof'])

    def test_invalid_inheritance_overrides_and_unsafe_conversions(self):
        cases = [
            'class A extends Missing {}',
            'class A extends A {}',
            'class A extends B {}\nclass B extends A {}',
            'let Parent = 1\nclass Child extends Parent {}',
            'class A { let x:int }\nclass B extends A { let x:int }',
            'class A { func f() = {} }\nclass B extends A { let f:int }',
            'class A { let f:int }\nclass B extends A { func f() = {} }',
            'class A { func f(n:int):int = { return n } }\n'
            'class B extends A { func f(n:string):int = { return 1 } }',
            'class A { func f():int = { return 1 } }\n'
            'class B extends A { func f():bool = { return true } }',
            'class A { func f(n:int):int = { return n } }\n'
            'class B extends A { func f():int = { return 1 } }',
            ANIMALS + 'let d:Dog = new Animal()',
            ANIMALS + 'let d = new Dog()\nlet r:ref[Animal] = ref d',
            ANIMALS + 'let a:Animal = new Animal()\nlet r:ref[Dog] = ref a',
            ANIMALS + 'let a:Animal = new Dog()\na.missing()',
            'class A {}\nclass B extends A { func extra() = {} }\n'
            'let a:A = new B()\na.extra()',
            'class A { func init(x:int) = {} }\nclass B extends A {}\nlet b = new B()',
        ]
        for source in cases:
            with self.subTest(source=source), self.assertRaises(TypeError):
                prepare(source)
