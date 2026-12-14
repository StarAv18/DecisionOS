# Practice without notes
|Concept|Implementation|
|---|---|
|Why authorize on the server?|Where does current reject expired cookies?|
|Why use cents?|Where is the discount applied once?|
|What makes a forecast leak?|Which slice excludes the target day?|
|Why can churn accuracy mislead?|Which checks suppress weak predictions?|
|How can a valid job become obsolete?|Which SQL predicates reject the stale write?|

Tradeoff. A JSON snapshot makes replacement atomic but scans the entire dataset. Design indexed item and order tables with composite tenant keys.

Exercise. Create three item lines across two orders with one discount. Predict sales, AOV and customers. Add a cancelled line and write a regression test proving totals stay unchanged.
