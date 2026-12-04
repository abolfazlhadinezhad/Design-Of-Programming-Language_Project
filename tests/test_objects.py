import unittest

from nitlang.errors import RuntimeError, SyntaxError, TypeError
from tests.support import execute, prepare


POINT = '''class Point {
let x:int
let y:int
func init(a:int, b:int) = { this.x = a
this.y = b }
func move(dx:int, dy:int) = { this.x = this.x + dx
this.y = this.y + dy }
}
'''


class ObjectTests(unittest.TestCase):
    def test_pdf_point_example(self):
        self.assertEqual(execute(POINT + 'let p = new Point(2, 3)\np.move(1, 1)\nprint(p.x)\nprint(p.y)'),
                         ['3', '4'])

    def test_instances_have_independent_field_cells(self):
        self.assertEqual(execute(POINT +
            'let a = new Point(7, 11)\nlet b = new Point(20, 30)\n'
            'a.move(2, 3)\nprint(a.x)\nprint(a.y)\nprint(b.x)\nprint(b.y)'),
            ['9', '14', '20', '30'])

    def test_field_assignment_and_object_aliasing(self):
        self.assertEqual(execute(POINT +
            'let a = new Point(1, 2)\nlet alias = a\nalias.x = 99\nprint(a.x)\n'
            'alias = new Point(3, 4)\nprint(a.x)\nprint(alias.x)'), ['99', '99', '3'])

    def test_default_initializer_and_controlled_uninitialized_read(self):
        self.assertEqual(execute('class Box { let value:int }\nlet b = new Box()\nb.value = 8\nprint(b.value)'), ['8'])
        with self.assertRaisesRegex(RuntimeError, "field 'value' is uninitialized"):
            execute('class Box { let value:int }\nlet b = new Box()\nprint(b.value)')

    def test_different_class_names_and_typed_fields(self):
        self.assertEqual(execute('''class Flag {
let enabled:bool
let label:string
func init(label:string) = { this.label = label
this.enabled = true }
func active():bool = { return this.enabled }
}
let flag = new Flag("ready")
print(flag.label)
print(flag.active())'''), ['ready', 'true'])

    def test_methods_are_bound_first_class_function_values(self):
        self.assertEqual(execute(POINT +
            'let p = new Point(1, 2)\nlet move:fn(int,int)->void = p.move\n'
            'let saved = p\np = new Point(20, 30)\nmove(4, 5)\nprint(saved.x)\nprint(p.x)'), ['5', '20'])

    def test_nested_field_access_and_object_return_types(self):
        self.assertEqual(execute(POINT + '''class Holder {
let point:Point
func init(p:Point) = { this.point = p }
func get():Point = { return this.point }
}
let h = new Holder(new Point(3, 4))
h.get().x = 9
print(h.point.x)
print(h.get().y)'''), ['9', '4'])

    def test_this_is_retained_by_returned_closure(self):
        self.assertEqual(execute('''class Counter {
let n:int
func init(n:int) = { this.n = n }
func reader() = { return lambda () -> this.n }
func step() = { this.n = this.n + 1 }
}
let a = new Counter(5)
let b = new Counter(20)
let readA = a.reader()
let readB = b.reader()
a.step()
print(readA())
print(readB())'''), ['6', '20'])

    def test_desugaring_visits_method_bodies(self):
        self.assertEqual(execute('''class Sum {
func run(n:int):int = { let total = 0
for i in range(0, n) { if i > 0 and true then { total = total + i } }
return total }
}
print(new Sum().run(4))'''), ['6'])

    def test_method_can_call_later_annotated_method(self):
        self.assertEqual(execute('''class Calc {
func twice(x:int):int = { return this.inc(this.inc(x)) }
func inc(x:int):int = { return x + 1 }
}
print(new Calc().twice(8))'''), ['10'])

    def test_reference_to_object_variable_can_rebind_it(self):
        self.assertEqual(execute(POINT +
            'let p = new Point(1, 2)\nlet r:ref[Point] = ref p\nr := new Point(9, 10)\nprint(p.y)'), ['10'])

    def test_object_lists_and_method_callbacks(self):
        self.assertEqual(execute(POINT +
            'let points:list[Point] = [new Point(1, 2), new Point(3, 4)]\n'
            'print(map(lambda (p:Point) -> p.x, points))'), ['[1, 3]'])

    def test_eager_constructor_arguments_and_method_receiver_order(self):
        self.assertEqual(execute('''class Calc {
let n:int
func init(a:int, b:int) = { this.n = a + b }
func add(x:int):int = { return this.n + x }
}
func mark(label:string, n:int):int = { print(label)
return n }
let c = new Calc(mark("first", 2), mark("second", 3))
func receiver():Calc = { print("receiver")
return c }
print(receiver().add(mark("argument", 4)))'''), ['first', 'second', 'receiver', 'argument', '9'])

    def test_methods_use_definition_scope_not_caller_scope(self):
        self.assertEqual(execute('let x = 10\nclass Reader { func read():int = { return x } }\n'
                                 'func caller():int = { let x = 99\nreturn new Reader().read() }\n'
                                 'print(caller())'), ['10'])

    def test_recursive_methods_and_bound_map_callbacks(self):
        self.assertEqual(execute('''class Math {
func fact(n:int):int = { if n == 0 then { return 1 } else { return n * this.fact(n - 1) } }
}
let m = new Math()
print(m.fact(5))
print(map(m.fact, [0, 3, 4]))'''), ['120', '[1, 6, 24]'])

    def test_invalid_object_programs_are_static_type_errors(self):
        cases = [
            'let p = new Missing()',
            'class A {}\nnew A(1)',
            POINT + 'let p = new Point(1)',
            POINT + 'let p = new Point(true, 2)',
            POINT + 'let p = new Point(1, 2)\np.move(1)',
            POINT + 'let p = new Point(1, 2)\np.move(1, "x")',
            POINT + 'let p = new Point(1, 2)\nprint(p.unknown)',
            POINT + 'let p = new Point(1, 2)\np.unknown = 1',
            POINT + 'let p = new Point(1, 2)\np.x = true',
            POINT + 'let p = new Point(1, 2)\np.move = lambda () -> 1',
            POINT + 'let p = new Point(1, 2)\np.init(1, 2)',
            'let n = 1\nprint(n.value)',
            'let n = 1\nn.value = 2',
            'print(this)',
            'class A { let n:void }',
            'class A { let n:Unknown }',
            'class A { let n:int\nlet n:int }',
            'class A { let f:int\nfunc f() = {} }',
            'class A { func f() = {}\nfunc f() = {} }',
            'class A {}\nclass A {}',
            '{ class A {} }',
            'class A { func init():int = { return 1 } }',
            'class A { func init() = { return 1 } }',
            'class A { func f():int = { return true } }',
            'class A {}\nclass B {}\nlet a:A = new B()',
            'class A {}\nlet a:A = 1',
        ]
        for source in cases:
            with self.subTest(source=source), self.assertRaises(TypeError):
                prepare(source)

    def test_field_initializers_are_outside_this_simple_syntax(self):
        with self.assertRaises(SyntaxError):
            prepare('class A { let x:int = 1 }')
