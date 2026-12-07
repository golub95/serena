codeunit 50101 BaseSetup
{
    procedure GetDefault(): Integer
    var
        BaseMgt: Codeunit BaseMgt;
    begin
        exit(BaseMgt.Foo());
    end;
}
