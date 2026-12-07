codeunit 50100 BaseMgt
{
    procedure Foo(): Integer
    begin
        exit(Helper());
    end;

    local procedure Helper(): Integer
    begin
        exit(1);
    end;
}
