codeunit 50300 Other
{
    procedure Baz(): Integer
    begin
        exit(Qux() + UndeclaredInOther);
    end;

    local procedure Qux(): Integer
    begin
        exit(2);
    end;
}
