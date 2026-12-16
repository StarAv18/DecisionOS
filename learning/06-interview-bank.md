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

## Deployment follow-up
1. Why can /health/ready return 200 while the UI fails? Which mount in api.py handles /?
2. Why use same-origin API requests? Which Next configuration supplies the development rewrite?
3. How does a static export change rendering? Which build flag selects it?
4. How do you prevent navigation from shadowing API routes? Where is StaticFiles registered?
5. How can a release succeed locally but fail publicly? Which GitHub Actions steps verify the hosted site?

Exercise. In a disposable local copy, build the static site and serve it on a second port. Compare the network requests with Next development mode. Explain the effects of a cold start in your own words.

## 2026-12-16 · Analytics and Power BI

Concepts to explain in English. Why count distinct orders? Why store cents? Why exclude incomplete comparisons? How does RLS differ from filtering a chart? Why can WAPE exceed 100%?

Implementation questions. Where is category validated? Which days supply evaluation predictions? How does analyze bucket Mondays? Which field binds the report to its dataset? What happens when renewal fails?

## 2026-12-16 · Retention and on-device analyst

Concept questions. What is inactivity? Why can random buyer IDs defeat prediction? Why separate model selection and evaluation? What does precision at 50 measure? Why verify generated answers?

Implementation questions. Which dates define labels? Where is the model selected? What checks suppress a ranking? How is the workspace chosen? When does the worker terminate?
