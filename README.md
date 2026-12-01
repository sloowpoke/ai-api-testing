# Swagger Petstore API regression

A Postman v2.1 collection for the public [Swagger Petstore demo](https://petstore3.swagger.io/api/v3/openapi.json). Each run generates a random pet ID and payload, then creates, reads, updates, reads, deletes, and verifies deletion of the same pet.

The collection defaults to `https://petstore3.swagger.io/api/v3` through the `baseUrl` collection variable. The public demo accepts these calls without credentials. The first five requests expect HTTP 200 and the last expects HTTP 404. The four successful pet responses are validated against the OpenAPI `Pet` schema and compared with the generated payload. OpenAPI specifies no response body schema for DELETE 200 or GET 404. The collection checks the text messages returned by the public demo for those responses.

## Run in Postman

Import `collections/petstore-collection.json` and run the entire collection in Collection Runner in its saved order. The create request generates and stores the ID and payloads for that run.

## Run from the command line

With Node.js and npm installed, run from the project root:

```sh
npx --yes newman run collections/petstore-collection.json \
  --reporters cli,json,junit \
  --reporter-json-export results/petstore.json \
  --reporter-junit-export reports/petstore.xml
```

Run without fail-fast options so that deletion still runs after assertion failures. An interrupted run or an unavailable API can prevent cleanup. If necessary, use the ID from the run output to delete that run’s pet and verify it returns 404.

## GitHub Actions reports

Open [API regression (Newman)](https://github.com/sloowpoke/ai-api-testing/actions/workflows/newman.yml), select a run, and find `newman-report` (JSON) and `newman-html-report` (HTML) under **Artifacts**. Extract the HTML artifact and open `index.html` in a browser.

The [GitHub Pages report](https://sloowpoke.github.io/ai-api-testing/) shows the latest published run from `main`. Newman assertion failures still fail the test job, and the generated HTML is still uploaded and published. If a run stops before generating HTML, Pages keeps the previous report.
