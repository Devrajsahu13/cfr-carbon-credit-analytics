// Query name: Monthly_Credits - aggregates the Python credit fact to project x pathway x month
let
    Source   = Csv.Document(File.Contents(DataFolder & "credit_calculations.csv"), [Delimiter=",", Encoding=65001]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"quantity", type number}, {"energy_mj", type number},
                 {"credits_base_t", type number}, {"credits_eer_scenario_t", type number},
                 {"credit_eligible", type logical}, {"activity_date", type date}}, "en-CA"),
    Grouped  = Table.Group(Typed, {"project_id", "credit_pathway", "month", "credit_status"}, {
                 {"quantity", each List.Sum([quantity]), type number},
                 {"energy_mj", each List.Sum([energy_mj]), type number},
                 {"credits_t", each List.Sum([credits_base_t]), type number},
                 {"records", each Table.RowCount(_), Int64.Type}})
in
    Grouped
