codeunit 50200 Consumer
{
    procedure Bar(): Integer
    var
        BaseMgt: Codeunit BaseMgt;
    begin
        exit(BaseMgt.Foo() + UndeclaredInConsumer);
    end;
}
