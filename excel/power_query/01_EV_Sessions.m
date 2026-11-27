// Query name: EV_Sessions  - loads cleaned EV sessions, types columns, keeps credit-eligible rows
let
    Source   = Csv.Document(File.Contents(DataFolder & "ev_charging_sessions.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed    = Table.TransformColumnTypes(Promoted, {
                 {"session_start", type datetime}, {"session_end", type datetime},
                 {"duration_min", type number}, {"energy_delivered", type number},
                 {"grid_ci_gco2e_mj", type number}, {"charging_revenue_cad", type number},
                 {"credit_eligible", type logical}}, "en-CA"),
    Eligible = Table.SelectRows(Typed, each [credit_eligible] = true),
    AddMonth = Table.AddColumn(Eligible, "month", each Date.ToText(DateTime.Date([session_start]), "yyyy-MM"), type text),
    AddMJ    = Table.AddColumn(AddMonth, "energy_mj", each [energy_delivered] * 3.6, type number)
in
    AddMJ
