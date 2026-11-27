// Query name: Projects_Merged - joins projects to clients (Merge Queries, left outer)
let
    P  = Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "projects.csv"), [Delimiter=","])),
    C  = Table.PromoteHeaders(Csv.Document(File.Contents(DataFolder & "clients.csv"), [Delimiter=","])),
    M  = Table.NestedJoin(P, {"client_id"}, C, {"client_id"}, "client", JoinKind.LeftOuter),
    E  = Table.ExpandTableColumn(M, "client", {"client_name", "sector"}),
    T  = Table.TransformColumnTypes(E, {{"assumed_ci_gco2e_mj", type number}}, "en-CA")
in
    T
