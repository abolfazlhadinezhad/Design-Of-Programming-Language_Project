# NITLang requirements traceability checklist

مرجع: `docs/PROJECT.pdf`، صفحات ۲ تا ۱۶. این checklist پس از بررسی
کد، اجرای تست‌های واقعی و اجرای نمونه‌ها در فاز ششم تهیه و در تحویل
نهایی با اسناد semantics، Hoare و PDF واقعی بازبینی شده است.
وجود کد یا یک توضیح نظری به‌تنهایی به‌معنای Completed نیست.

وضعیت‌ها:

- **Verified**: قابلیت در محدودهٔ ذکرشده پیاده‌سازی و با تست/نمونهٔ واقعی بررسی شده است.
- **Partial**: بخشی موجود است، اما الزام کامل هنوز تأمین نشده است.
- **Pending**: مدرک لازم برای انجام آن وجود ندارد؛ Completed اعلام نشده است.
- **Conditional**: الزام وابسته به تعداد اعضاست که هنوز مشخص نشده است.
- **Human review**: مربوط به ارائه، تسلط و ارزیابی دانشجوست؛ با تست نرم‌افزار اثبات نمی‌شود.

اطلاعات صریحی دربارهٔ تعداد اعضا یا فایل CONTRIBUTIONS موجود نیست.
طبق درخواست فاز ششم، فعلاً **پروژه فردی فرض می‌شود**؛ این فرض، تأیید
قطعی عضویت نیست. Pattern Matching تنها extension انتخاب‌شده است.
اگر دونفره‌بودن بعداً مشخص شود، extension دوم و سهم اعضا لازم می‌شوند.

## زبان، runtime و VM

مسیرهای فایل در جدول نسبت به ریشهٔ مخزن‌اند. شناسه‌های `tests.*`
تست‌های واقعی unittest هستند و می‌توان همان شناسه را به
`python -m unittest -v` داد. چند الزام هم‌پوشان ممکن است یک تست مشترک
داشته باشند؛ تست‌های بیشتر در فایل‌های ارجاع‌شده نیز وجود دارند.

| Requirement / PDF page | Status | Code | Related test | Executable sample | Limitation / decision |
| --- | --- | --- | --- | --- | --- |
| دریافت source متنی و مسیر مفهومی front-end تا اجرا؛ ص۲–۳ | Verified | `nitlang/__main__.py`, `nitlang/lexer.py`, `nitlang/parser.py` | `tests.test_cli.CLITests.test_runs_example_file_from_the_command_line` | `examples/01_basics.nit` | فایل UTF-8، اجرای CLI؛ معماری قبلی حفظ شده است |
| int، bool و string؛ ص۳ | Verified | `nitlang/nodes.py`, `nitlang/checker.py`, `nitlang/interpreter.py` | `tests.test_checker.TypeCheckerTests.test_accepts_annotated_inferred_and_all_primitive_types` | `examples/13_pdf_examples.nit` | bool از int متمایز است؛ float جزو حداقل PDF نیست |
| رد عملیات ناسازگار؛ ص۳ | Verified | `nitlang/checker.py` | `tests.test_integration.PDFAndIntegrationCLITests.test_pdf_invalid_programs_report_real_errors` | `examples/13_pdf_examples.nit` | نمونهٔ مثبت؛ برنامه‌های منفی داخل تست ساخته می‌شوند |
| عملگرهای `+ - * /`؛ ص۴ | Verified | `nitlang/parser.py`, `nitlang/interpreter.py`, `nitlang/checker.py` | `tests.test_interpreter.InterpreterTests.test_arithmetic_precedence_and_parentheses` | `examples/01_basics.nit` | تقسیم صحیح به‌سمت صفر؛ منفی در expression به‌شکل `0 - n` |
| `== != < > <= >=` و bool؛ ص۴ | Verified | `nitlang/checker.py`, `nitlang/interpreter.py` | `tests.test_interpreter.InterpreterTests.test_values_and_comparisons` | `examples/09_vm.nit` | ترتیب فقط int؛ برابری primitiveهای هم‌نوع |
| تقدم ثابت عملگرها؛ ص۴ | Verified | `nitlang/parser.py` | `tests.test_parser.ParserTests.test_operator_precedence_and_parentheses_shape_the_ast` | `examples/01_basics.nit` | جدول تقدم در language-spec موجود است |
| خطای کنترل‌شدهٔ تقسیم بر صفر؛ ص۴،۱۳ | Verified | `nitlang/interpreter.py`, `nitlang/errors.py`, `nitlang/vm.py` | `tests.test_vm.VirtualMachineTests.test_division_error_has_the_same_message_and_source_position` | `examples/09_vm.nit` | نمونه short-circuit را نشان می‌دهد؛ خطای واقعی در تست ایجاد می‌شود |
| let با/بدون annotation و assignment؛ ص۴ | Verified | `nitlang/environment.py`, `nitlang/memory.py`, `nitlang/checker.py` | `tests.test_checker.TypeCheckerTests.test_shadowing_is_local_and_assignment_updates_the_outer_binding` | `examples/04_references.nit` | assignment نوع binding را عوض نمی‌کند |
| نام تعریف‌نشده؛ ص۴،۱۳ | Verified | `nitlang/checker.py` | `tests.test_checker.TypeCheckerTests.test_checks_undefined_reads_and_assignment_targets` | `examples/13_pdf_examples.nit` | برنامه‌های نامعتبر در تست‌ها؛ رد پیش از اجرا |
| lexical/static scope و استقلال binding؛ ص۵ | Verified | `nitlang/environment.py`, `nitlang/interpreter.py` | `tests.test_functions_runtime.FunctionRuntimeTests.test_scope_is_lexical_not_dynamic` | `examples/13_pdf_examples.nit` | capture نام‌ها به Cellهای زنده اشاره می‌کند |
| conditional و loop؛ ص۵ | Verified | `nitlang/parser.py`, `nitlang/checker.py`, `nitlang/interpreter.py` | `tests.test_interpreter.InterpreterTests.test_if_and_else_choose_one_block` | `examples/13_pdf_examples.nit` | شرط باید bool باشد |
| while و تغییر متغیر بیرونی؛ ص۵ | Verified | `nitlang/interpreter.py`, `nitlang/environment.py` | `tests.test_interpreter.InterpreterTests.test_while_loop_updates_outer_variable` | `examples/13_pdf_examples.nit` | break/continue جزو زبان انتخاب‌شده نیست |
| تعریف، call، پارامتر، نتیجه و return تابع؛ ص۵–۶ | Verified | `nitlang/nodes.py`, `nitlang/checker.py`, `nitlang/interpreter.py` | `tests.test_functions_runtime.FunctionRuntimeTests.test_function_values_returns_and_void_calls` | `examples/02_functions.nit` | پارامترها type annotation دارند؛ void پشتیبانی می‌شود |
| recursion و محیط مستقل call؛ ص۶ | Verified | `nitlang/interpreter.py`, `nitlang/checker.py` | `tests.test_functions_runtime.FunctionRuntimeTests.test_factorial_recursion_and_zero_boundary` | `examples/02_functions.nit` | نتیجهٔ recursive function به annotation نیاز دارد؛ محدودیت پشتهٔ Python کنترل می‌شود |
| خطای تعداد/نوع آرگومان؛ ص۶،۸–۹ | Verified | `nitlang/checker.py` | `tests.test_functions_checker.FunctionTypeCheckerTests.test_rejects_wrong_argument_count_and_type` | `examples/02_functions.nit` | برنامه‌های منفی داخل تست‌اند |
| lambda و function value؛ ص۶ | Verified | `nitlang/nodes.py`, `nitlang/interpreter.py`, `nitlang/checker.py` | `tests.test_functions_runtime.FunctionRuntimeTests.test_lambda_is_a_first_class_value_and_can_be_passed` | `examples/03_functional.nit` | بدنهٔ lambda یک expression است |
| حداقل یک higher-order operation؛ ص۶ | Verified | `nitlang/interpreter.py`, `nitlang/checker.py` | `tests.test_lists_runtime.ListRuntimeTests.test_map_applies_lambda_to_every_list_item` | `examples/03_functional.nit` | map مستقیم؛ filter/reduce/sort لازم نیست و اضافه نشده |
| closure محیط lexical را نگه دارد؛ ص۶–۷ | Verified | `nitlang/environment.py`, `nitlang/interpreter.py` | `tests.test_integration.IntegrationTests.test_closures_locals_and_reference_mutation_with_varied_inputs` | `examples/12_integration.nit` | محیط callهای جدا مستقل است؛ captured mutation قابل مشاهده است |
| list ساده و عناصر سازگار؛ ص۷،۹ | Verified | `nitlang/nodes.py`, `nitlang/checker.py`, `nitlang/interpreter.py` | `tests.test_lists_runtime.ListRuntimeTests.test_map_on_empty_list_returns_empty_list_without_calling_function` | `examples/03_functional.nit` | ساخت، چاپ، map؛ بدون indexing یا تغییر عنصر |
| reference و mutation مطابق `ref a` و `:=`؛ ص۷ | Verified | `nitlang/memory.py`, `nitlang/environment.py`, `nitlang/interpreter.py` | `tests.test_references.ReferenceTests.test_pdf_reference_assignment_and_aliases` | `examples/04_references.nit` | ref فقط نام متغیر می‌گیرد؛ dereference جدید نداریم |
| تمایز value/variable/reference/location؛ ص۷ | Verified | `nitlang/memory.py`, `nitlang/environment.py` | `tests.test_memory.MemoryTests.test_variable_name_location_and_value_are_distinct` | `examples/04_references.nit` | Cell واقعی با هویت مستقل؛ RAM شبیه‌سازی نشده است |
| Surface/Core و دو sugar؛ ص۸ | Verified | `nitlang/desugar.py`, `nitlang/nodes.py` | `tests.test_desugar.ForDesugaringTests.test_surface_for_becomes_only_core_nodes_without_mutating_input` | `examples/05_desugaring.nit` | فقط for و and پایین می‌آیند؛ Match یک Core feature است |
| loop سطح بالاتر؛ ص۸ | Verified | `nitlang/desugar.py` | `tests.test_desugar.ForDesugaringTests.test_bounds_evaluated_once_in_order_even_for_empty_range` | `examples/14_vm_integration.nit` | start-inclusive/end-exclusive؛ گام مثبت یک؛ scope محلی هر تکرار |
| sugar دوم و short-circuit؛ ص۸ | Verified | `nitlang/desugar.py`, `nitlang/interpreter.py` | `tests.test_desugar.AndDesugaringTests.test_false_left_operand_skips_division_by_zero` | `examples/05_desugaring.nit` | and انتخاب شده؛ or الزام مستقل نیست |
| Type Checker واقعی پیش از اجرا؛ ص۸–۹ | Verified | `nitlang/__main__.py`, `nitlang/checker.py` | `tests.test_cli.CLITests.test_phase_four_static_errors_prevent_all_output` | `examples/13_pdf_examples.nit` | Type Errorهای برنامهٔ منفی هیچ stdout قبلی ندارند |
| جدول Variable Assignment / Arithmetic / Comparison؛ ص۹ | Verified | `nitlang/checker.py` | `tests.test_checker.TypeCheckerTests.test_checks_arithmetic_and_comparison_operand_types` | `examples/09_vm.nit` | primitive equality؛ object equality اضافه نشده |
| جدول Function Arguments / Return؛ ص۹ | Verified | `nitlang/checker.py` | `tests.test_functions_checker.FunctionTypeCheckerTests.test_rejects_wrong_or_missing_return_values` | `examples/02_functions.nit` | تحلیل return محافظه‌کار است؛ no Any عمومی |
| جدول Condition / Lists؛ ص۹ | Verified | `nitlang/checker.py` | `tests.test_checker.TypeCheckerTests.test_checks_boolean_conditions`, `tests.test_functions_checker.FunctionTypeCheckerTests.test_checks_homogeneous_and_annotated_lists` | `examples/03_functional.nit` | condition bool؛ لیست خالی bottom داخلی دارد |
| class، object و field؛ ص۹ | Verified | `nitlang/nodes.py`, `nitlang/checker.py`, `nitlang/interpreter.py` | `tests.test_objects.ObjectTests.test_pdf_point_example` | `examples/06_objects.nit` | کلاس top-level؛ فیلد typed بدون initializer اعلان |
| constructor/init و field assignment؛ ص۹–۱۰ | Verified | `nitlang/checker.py`, `nitlang/interpreter.py` | `tests.test_objects.ObjectTests.test_default_initializer_and_controlled_uninitialized_read` | `examples/06_objects.nit` | init یا default zero-arg؛ خواندن field مقداردهی‌نشده Runtime Error |
| this و method؛ ص۹ | Verified | `nitlang/parser.py`, `nitlang/interpreter.py` | `tests.test_objects.ObjectTests.test_methods_are_bound_first_class_function_values` | `examples/06_objects.nit` | detached method receiver اصلی را حفظ می‌کند |
| جدول Method Calls؛ ص۹ | Verified | `nitlang/checker.py` | `tests.test_objects.ObjectTests.test_invalid_object_programs_are_static_type_errors` | `examples/06_objects.nit` | کنترل نام، arity، پارامتر، return و نوع field |
| single inheritance و inherited lookup؛ ص۱۰ | Verified | `nitlang/checker.py`, `nitlang/interpreter.py` | `tests.test_inheritance.InheritanceTests.test_inherited_initializer_and_fields_are_independent` | `examples/07_inheritance.nit` | والد قبلاً تعریف‌شده؛ چرخه/والد نامعتبر رد می‌شود؛ super نداریم |
| overriding و polymorphism/dynamic dispatch؛ ص۱۰ | Verified | `nitlang/checker.py`, `nitlang/interpreter.py` | `tests.test_inheritance.InheritanceTests.test_pdf_parent_typed_variable_dispatches_to_actual_object` | `examples/07_inheritance.nit` | امضای override دقیق؛ child→parent مجاز، برعکس ممنوع |
| try/catch/throw و nearest handler؛ ص۱۰–۱۱ | Verified | `nitlang/parser.py`, `nitlang/checker.py`, `nitlang/interpreter.py` | `tests.test_exceptions.ExceptionTests.test_nearest_nested_handler_and_rethrow` | `examples/08_exceptions.nit` | payload فقط string؛ finally/hierarchy نداریم |
| exception بدون handler کنترل‌شده؛ ص۱۱ | Verified | `nitlang/interpreter.py`, `nitlang/errors.py` | `tests.test_exceptions.ExceptionTests.test_uncaught_exception_is_a_controlled_language_error` | `examples/08_exceptions.nit` | نمونه handled است؛ uncaught case در تست؛ return و Python error گرفته نمی‌شوند |
| Eager/Call-by-Value پیش‌فرض؛ ص۱۱ | Verified | `nitlang/interpreter.py` | `tests.test_functions_runtime.FunctionRuntimeTests.test_eager_argument_division_error_occurs_even_when_parameter_is_unused` | `examples/02_functions.nit` | lazy فعال نیست؛ حالت اختیاری انتخاب نشده است |
| VM در کنار Tree-Walk؛ ص۱۱–۱۲ | Verified | `nitlang/__main__.py`, `nitlang/compiler.py`, `nitlang/vm.py` | `tests.test_vm_cli.VMCommandLineTests.test_cli_vm_and_listing_do_not_fall_back_to_interpreter` | `examples/09_vm.nit` | flagهای --vm/--bytecode؛ بدون fallback |
| subset VM: Literal values؛ ص۱۱ | Verified | `nitlang/compiler.py`, `nitlang/vm.py` | `tests.test_vm.VirtualMachineTests.test_literals_and_print_format_match_interpreter` | `examples/10_vm_trace.nit` | فقط primitiveها؛ list/ref/object در VM نیست |
| subset VM: Arithmetic؛ ص۱۱ | Verified | `nitlang/compiler.py`, `nitlang/vm.py` | `tests.test_vm.VirtualMachineTests.test_precedence_and_every_arithmetic_operator` | `examples/09_vm.nit` | تقسیم صحیح به‌سمت صفر |
| subset VM: Comparison؛ ص۱۱ | Verified | `nitlang/compiler.py`, `nitlang/vm.py` | `tests.test_vm.VirtualMachineTests.test_every_comparison_and_matching_primitive_equality` | `examples/09_vm.nit` | همان قواعد primitiveها |
| subset VM: Variables؛ ص۱۱ | Verified | `nitlang/compiler.py`, `nitlang/vm.py` | `tests.test_vm.VirtualMachineTests.test_block_shadowing_with_different_types` | `examples/14_vm_integration.nit` | جدول scopeها و DEFINE جدا از STORE |
| subset VM: Assignment؛ ص۱۱ | Verified | `nitlang/compiler.py`, `nitlang/vm.py` | `tests.test_vm.VirtualMachineTests.test_variables_assignment_and_nearest_enclosing_binding` | `examples/14_vm_integration.nit` | به‌روزرسانی نزدیک‌ترین binding |
| subset VM: Print؛ ص۱۱ | Verified | `nitlang/vm.py` | `tests.test_vm.VirtualMachineTests.test_literals_and_print_format_match_interpreter` | `examples/10_vm_trace.nit` | bool کوچک و string بدون quotation اضافی |
| subset VM: Conditional jump؛ ص۱۱ | Verified | `nitlang/compiler.py`, `nitlang/vm.py`, `nitlang/bytecode.py` | `tests.test_vm.VirtualMachineTests.test_if_else_and_if_without_else` | `examples/09_vm.nit` | آدرس مطلق و شرط bool |
| subset VM: Loop و compiler واقعی؛ ص۱۱–۱۲ | Verified | `nitlang/compiler.py`, `nitlang/vm.py` | `tests.test_integration.IntegrationTests.test_vm_and_interpreter_agree_on_integrated_desugared_programs` | `examples/14_vm_integration.nit` | for/and همان Desugaring مشترک؛ VM واقعاً bytecode را اجرا می‌کند |
| مستندسازی instruction set؛ ص۱۲،۱۴ | Verified | `nitlang/bytecode.py`, `docs/bytecode.md` | `tests.test_vm.VirtualMachineTests.test_trace_records_real_pc_and_stack_before_each_instruction` | `examples/10_vm_trace.nit` | ISA و trace اجرایی موجود است؛ trace جای Formal Semantics نیست |
| Extension واقعی در زبان و runtime؛ ص۱۳ | Verified | `nitlang/lexer.py`, `nitlang/parser.py`, `nitlang/nodes.py`, `nitlang/checker.py`, `nitlang/interpreter.py` | `tests.test_match.MatchTests.test_requested_match_example` | `examples/11_match.nit` | Pattern Matching؛ literal و wildcard، نه تابع کتابخانه‌ای |
| تست و طراحی مستقل Extension؛ ص۱۳ | Verified | `docs/language-spec.md`, `tests/test_match.py`, `tests/test_match_parser.py` | `tests.test_match.MatchTests.test_subject_is_evaluated_exactly_once` | `examples/11_match.nit` | wildcard دقیقاً یکی و نهایی؛ همهٔ شاخه‌ها statically checked |
| حداقل یک extension برای فردی؛ ص۱۳ | Verified under assumption | `nitlang/nodes.py`, `nitlang/interpreter.py` | `tests.test_match.MatchTests.test_first_matching_arm_wins_and_duplicate_literals_are_allowed` | `examples/11_match.nit` | فردی‌بودن فرض است، نه اطلاعات تأییدشده |
| دو extension متفاوت برای دونفره؛ ص۱۳ | Conditional / not implemented | — | — | — | تعداد اعضا مشخص نیست؛ lazy افزوده نشده؛ اگر دونفره باشد الزام باز است |
| Syntax/Type/Runtime Error مشخص و بدون crash معمول؛ ص۱۳–۱۴ | Verified for tested cases | `nitlang/errors.py`, `nitlang/__main__.py` | `tests.test_cli.CLITests.test_reports_syntax_type_and_undefined_name_errors_without_tracebacks` | `examples/13_pdf_examples.nit` | ادعای اثبات نبود هر crash ممکن نشده؛ خطاهای PDF و bytecode تست دارند |
| Normal، boundary، scope، recursion، closure؛ ص۱۴ | Verified | `tests/test_interpreter.py`, `tests/test_functions_runtime.py`, `tests/test_integration.py` | `tests.test_integration.IntegrationTests.test_recursion_with_match_expression_and_boundary` | `examples/12_integration.nit` | ورودی‌های متفاوت و fact(0) در تست‌ها |
| Type/Runtime Error، OOP، inheritance، exception، VM و extension tests؛ ص۱۴ | Verified | `tests/test_integration.py`, `tests/test_vm.py`, `tests/test_match.py` | `tests.test_integration.PDFAndIntegrationCLITests.test_pdf_invalid_programs_report_real_errors` | `examples/12_integration.nit`, `examples/14_vm_integration.nit` | تست‌های مثبت و منفی، نه فقط نمایش خروجی |
| ترکیب featureها و داده/نام‌های متفاوت؛ ص۱۶ | Verified for tested programs | `tests/test_integration.py` | `tests.test_integration.IntegrationTests.test_inheritance_exception_and_match_with_different_class_names` | `examples/12_integration.nit` | موفقیت تست، تضمین تمام برنامه‌های دیده‌نشده نیست |
| اجرا از پیاده‌سازی واقعی، بدون hard-code خروجی؛ ص۱۴،۱۶ | Verified for tested paths | `nitlang/interpreter.py`, `nitlang/vm.py` | `tests.test_vm.VirtualMachineTests.test_vm_never_calls_tree_walk_interpreter` | `examples/13_pdf_examples.nit`, `examples/14_vm_integration.nit` | expected output داخل تست مجاز است؛ engine مقادیر را واقعاً محاسبه می‌کند |

## اسناد نهایی، گروه و الزامات انسانی

| Requirement / PDF page | Status | Code / document evidence | Related test | Executable sample | Limitation / remaining work |
| --- | --- | --- | --- | --- | --- |
| Operational Semantics: arithmetic؛ ص۱۲ | Documented; example verified | `docs/formal-semantics.md`, `nitlang/interpreter.py` | `tests.test_final_examples.FinalExampleTests.test_semantics_examples` | `examples/17_semantics.nit` | قواعد ترتیب چپ/راست، effect store و truncation؛ نه اثبات کل engine |
| Operational Semantics: variable lookup؛ ص۱۲ | Documented; example verified | `docs/formal-semantics.md`, `nitlang/environment.py` | `tests.test_final_examples.FinalExampleTests.test_semantics_examples` | `examples/17_semantics.nit` | rho نام به Cell؛ sigma محتوای Cell؛ lexical lookup |
| Operational Semantics: conditional؛ ص۱۲ | Documented; example verified | `docs/formal-semantics.md`, `nitlang/interpreter.py` | `tests.test_final_examples.FinalExampleTests.test_semantics_examples` | `examples/17_semantics.nit` | هر دو قانون true/false و حالت بدون else؛ branch انتخابی |
| Operational Semantics: function call؛ ص۱۲ | Documented; example verified | `docs/formal-semantics.md`, `nitlang/interpreter.py` | `tests.test_final_examples.FinalExampleTests.test_semantics_examples` | `examples/17_semantics.nit` | callee/args در caller و body در child محیط تعریف؛ fresh parameter Cells |
| حداقل یک Denotational Semantics؛ ص۱۲ | Documented; example verified | `docs/formal-semantics.md` | `tests.test_final_examples.FinalExampleTests.test_semantics_examples` | `examples/17_semantics.nit` | فقط subset خالص؛ به call/IO/mutation تعمیم داده نشده |
| Hoare Logic: assignment؛ ص۱۲ | Documented; program verified | `docs/hoare-logic.md` | `tests.test_final_examples.FinalExampleTests.test_assignment_with_varied_initial_states` | `examples/15_hoare_assignment.nit` | pre/program/post و قاعدهٔ substitution؛ proof دستی، نه test به‌جای proof |
| Hoare Logic: loop؛ ص۱۲ | Documented; program verified | `docs/hoare-logic.md` | `tests.test_final_examples.FinalExampleTests.test_loop_example_and_boundaries` | `examples/16_hoare_loop.nit` | invariant، حفظ، خروج و variant برای خاتمه؛ n صحیح نامنفی |
| source، tests، samples و README؛ ص۱۴ | Prepared and verified | `README.md`, `nitlang/__main__.py`, `docs/figures/verification.json` | `tests.test_final_examples.FinalExampleTests.test_assignment_example` | `examples/13_pdf_examples.nit` | فایل خام فونت و صورت‌پروژه محلی/ignored باقی‌اند؛ حذف نشده‌اند |
| گزارش کامل پروژه؛ ص۱۴ | Generated and reviewed | `docs/report.pdf`, `docs/report-source.html`, `docs/figures/report-qa.json` | — | `examples/17_semantics.nit` | ۲۴ صفحهٔ A4 رندر/بازبینی؛ مشخصات دانشجو خالی و گروه فرضی؛ PDF عمومی outlined است |
| فایل CONTRIBUTIONS و سهم اعضا؛ ص۱۴–۱۵ | Conditional | فایل موجود نیست و نام/سهم عضوها معلوم نیست | — | — | تحت فرض فردی لازم نیست؛ اگر دونفره باشد باید اطلاعات واقعی ثبت شود |
| گروه حداکثر دو نفر و انتخاب individual/2-person؛ ص۲،۱۵ | Unconfirmed / assumed individual | اطلاعات قطعی گروه در مخزن پیدا نشد | — | — | از تعداد commit یا ابزارهای AI، تعداد اعضا استنتاج نشده |
| مسئولیت مشترک و تسلط اعضا در گروه دونفره؛ ص۲،۱۵ | Human review / conditional | گزارش‌های فازها می‌توانند کمک آموزشی باشند | — | — | قابل تأیید با تست خودکار نیست |
| ارائهٔ حضوری، تسلط بر کد و پرسش‌وپاسخ؛ ص۱۵–۱۶ | Human review / pending | `docs/presentation-guide.md`, `docs/language-spec.md` | — | — | راهنمای تمرین آماده؛ هیچ ارائه/تسلط انسانی توسط agent تأیید نشده |
| اجرای test caseهای دیده‌نشده بدون تغییر؛ ص۱۶ | Human review; integration evidence present | `tests/test_integration.py` | `tests.test_integration.IntegrationTests.test_closures_locals_and_reference_mutation_with_varied_inputs` | `examples/12_integration.nit` | تست‌های متنوع کمک می‌کنند؛ نتیجهٔ ارائهٔ آینده معلوم نیست |
| مسئولیت کد و رعایت ضوابط منابع/AI؛ ص۱۶ | Human responsibility | کد و توضیحات قابل مطالعه‌اند؛ ادعای تسلط/اصالت اثبات‌نشده نشده | — | — | دانشجو باید کد را بفهمد؛ طبق PDF استفاده از AI در ارائه مجاز نیست |

سایر extensionهای مجاز در صفحهٔ ۱۳ گزینهٔ انتخاب‌اند، نه الزام هم‌زمان:
Lazy Evaluation، Type Inference پیشرفته، GC، CPS، Generics و Generator
در این فاز انتخاب نشده‌اند. استنتاج ساختاری سادهٔ قبلی، به‌عنوان یک
extension دوم شمرده نشده است.

نتیجه: قابلیت‌های runtime، extension فردی و اسناد الزامی semantics،
Hoare و گزارش، شواهد واقعی دارند و برای تحویل فنی آماده‌اند. وضعیت
گروه همچنان فرضی است؛ اگر دونفره باشد extension دوم و CONTRIBUTIONS
لازم می‌شود. مشخصات جلد و ارائهٔ انسانی توسط دانشجو تکمیل/تأیید می‌شوند.
وضعیت push با مقایسهٔ SHA محلی و origin/main در خلاصهٔ تحویل نهایی
اعلام می‌شود؛ وجود این checklist به‌تنهایی اثبات push یا تسلط انسانی نیست.
