-- Проверки видимости выполняются с правами вызывающего: политики RLS действуют.
-- include-function: 007_application_operations.require_conference
-- include-function: 007_application_operations.require_registration
-- include-function: 007_application_operations.register_owned_participant
-- include-function: 007_application_operations.confirm_owned_registration
-- include-function: 007_application_operations.cancel_owned_registration
-- include-function: 007_application_operations.set_owned_capacity
-- Секция и все доклады создаются атомарно. Любая ошибка откатывает всю операцию.
-- include-function: 007_application_operations.create_program
REVOKE ALL ON FUNCTION
    lab1.require_conference (bigint),
    lab1.require_registration (bigint, bigint),
    lab1.register_owned_participant (bigint, bigint),
    lab1.confirm_owned_registration (bigint, bigint, numeric),
    lab1.cancel_owned_registration (bigint, bigint, text),
    lab1.set_owned_capacity (bigint, integer),
    lab1.create_program (jsonb, jsonb)
FROM PUBLIC;
