let
    Source = PostgreSQL.Database(PgServer, PgDatabase, [CreateNavigationProperties=false]),
    Fact = Source{[Schema="decision_bi",Item="forecasts"]}[Data]
in
    Fact
