let
    Source = PostgreSQL.Database(PgServer, PgDatabase, [CreateNavigationProperties=false]),
    Fact = Source{[Schema="decision_bi",Item="scenarios"]}[Data]
in
    Fact
