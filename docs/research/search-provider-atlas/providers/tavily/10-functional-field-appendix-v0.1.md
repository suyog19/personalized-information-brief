# Functional field appendix

Generated from frozen structural JSON. Exact input/response/security/default/bound/ref declarations remain in the linked JSON. This readable projection walks nested schema properties and unions. Missing declarations are not invented. Enums are declarations, not verified live acceptance.

[Main contract](sources/rest-contracts.json) / [Enterprise contract](sources/enterprise-contracts.json).

## POST /search

Origin: `https://api.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `body(application/json)` | yes | `{"type":"object"}` |
| `body(application/json).query` | yes | `{"type":"string"}` |
| `body(application/json).search_depth` | no/undeclared | `{"type":"string","default":"basic","enum":["advanced","basic","fast","ultra-fast"]}` |
| `body(application/json).chunks_per_source` | no/undeclared | `{"type":"integer","default":3,"minimum":1,"maximum":3}` |
| `body(application/json).max_results` | no/undeclared | `{"type":"integer","default":10,"minimum":0,"maximum":20}` |
| `body(application/json).topic` | no/undeclared | `{"type":"string","default":"general","enum":["general","news","finance"]}` |
| `body(application/json).time_range` | no/undeclared | `{"type":"string","default":null,"enum":["day","week","month","year","d","w","m","y"]}` |
| `body(application/json).start_date` | no/undeclared | `{"type":"string","default":null}` |
| `body(application/json).end_date` | no/undeclared | `{"type":"string","default":null}` |
| `body(application/json).include_published_date` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).filter_by_published_date` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).include_answer` | no/undeclared | `{"default":false}` |
| `body(application/json).include_answer/oneOf/0` | no/undeclared | `{"type":"boolean"}` |
| `body(application/json).include_answer/oneOf/1` | no/undeclared | `{"type":"string","enum":["basic","advanced"]}` |
| `body(application/json).include_raw_content` | no/undeclared | `{"default":false}` |
| `body(application/json).include_raw_content/oneOf/0` | no/undeclared | `{"type":"boolean"}` |
| `body(application/json).include_raw_content/oneOf/1` | no/undeclared | `{"type":"string","enum":["markdown","text"]}` |
| `body(application/json).include_images` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).include_image_descriptions` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).include_favicon` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).include_domains` | no/undeclared | `{"type":"array","default":[]}` |
| `body(application/json).include_domains[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).exclude_domains` | no/undeclared | `{"type":"array","default":[]}` |
| `body(application/json).exclude_domains[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).include_domains_mode` | no/undeclared | `{"type":"string","default":"restrict","enum":["restrict","prefer"]}` |
| `body(application/json).country` | no/undeclared | `{"type":"string","default":null,"enum":["afghanistan","albania","algeria","andorra","angola","argentina","armenia","australia","austria","azerbaijan","bahamas","bahrain","bangladesh","barbados","belarus","belgium","belize","benin","bhutan","bolivia","bosnia and herzegovina","botswana","brazil","brunei","bulgaria","burkina faso","burundi","cambodia","cameroon","canada","cape verde","central african republic","chad","chile","china","colombia","comoros","congo","costa rica","croatia","cuba","cyprus","czech republic","denmark","djibouti","dominican republic","ecuador","egypt","el salvador","equatorial guinea","eritrea","estonia","ethiopia","fiji","finland","france","gabon","gambia","georgia","germany","ghana","greece","guatemala","guinea","haiti","honduras","hungary","iceland","india","indonesia","iran","iraq","ireland","israel","italy","jamaica","japan","jordan","kazakhstan","kenya","kuwait","kyrgyzstan","latvia","lebanon","lesotho","liberia","libya","liechtenstein","lithuania","luxembourg","madagascar","malawi","malaysia","maldives","mali","malta","mauritania","mauritius","mexico","moldova","monaco","mongolia","montenegro","morocco","mozambique","myanmar","namibia","nepal","netherlands","new zealand","nicaragua","niger","nigeria","north korea","north macedonia","norway","oman","pakistan","panama","papua new guinea","paraguay","peru","philippines","poland","portugal","qatar","romania","russia","rwanda","saudi arabia","senegal","serbia","singapore","slovakia","slovenia","somalia","south africa","south korea","south sudan","spain","sri lanka","sudan","sweden","switzerland","syria","taiwan","tajikistan","tanzania","thailand","togo","trinidad and tobago","tunisia","turkey","turkmenistan","uganda","ukraine","united arab emirates","united kingdom","united states","uruguay","uzbekistan","venezuela","vietnam","yemen","zambia","zimbabwe"]}` |
| `body(application/json).language` | no/undeclared | `{"type":"string","default":null}` |
| `body(application/json).filter_by_language` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).auto_parameters` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).exact_match` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).include_usage` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).safe_search` | no/undeclared | `{"type":"boolean","default":false}` |
| `response 200 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).query` | yes | `{"type":"string"}` |
| `response 200 (application/json).answer` | yes | `{"type":"string"}` |
| `response 200 (application/json).images` | yes | `{"type":"array"}` |
| `response 200 (application/json).images[]` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).images[].url` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results` | yes | `{"type":"array"}` |
| `response 200 (application/json).results[]` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).results[].title` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].url` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].content` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].score` | no/undeclared | `{"type":"number","format":"float"}` |
| `response 200 (application/json).results[].raw_content` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].published_date` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].favicon` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].images` | no/undeclared | `{"type":"array"}` |
| `response 200 (application/json).results[].images[]` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).results[].images[].url` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].id` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).auto_parameters` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).response_time` | yes | `{"type":"number","format":"float"}` |
| `response 200 (application/json).usage` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).request_id` | no/undeclared | `{"type":"string"}` |
| `response 400 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 401 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 432 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 433 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 header Retry-After` | no/undeclared | `{"$ref":"#/components/headers/RetryAfter"}` |
| `response 500 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 422 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ValidationError"}` |

## POST /extract

Origin: `https://api.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `body(application/json)` | yes | `{"type":"object"}` |
| `body(application/json).urls/oneOf/0` | no/undeclared | `{"type":"string"}` |
| `body(application/json).urls/oneOf/1` | no/undeclared | `{"type":"array","minItems":1,"maxItems":20}` |
| `body(application/json).urls/oneOf/1[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).query` | no/undeclared | `{"type":"string"}` |
| `body(application/json).chunks_per_source` | no/undeclared | `{"type":"integer","default":3,"minimum":1,"maximum":5}` |
| `body(application/json).extract_depth` | no/undeclared | `{"type":"string","default":"basic","enum":["basic","advanced"]}` |
| `body(application/json).include_images` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).include_favicon` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).format` | no/undeclared | `{"type":"string","default":"markdown","enum":["markdown","text"]}` |
| `body(application/json).timeout` | no/undeclared | `{"type":"number","default":"None","minimum":1.0,"maximum":60.0,"format":"float"}` |
| `body(application/json).include_usage` | no/undeclared | `{"type":"boolean","default":false}` |
| `response 200 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).results` | no/undeclared | `{"type":"array"}` |
| `response 200 (application/json).results[]` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).results[].url` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].raw_content` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].images` | no/undeclared | `{"type":"array"}` |
| `response 200 (application/json).results[].images[]` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].favicon` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).failed_results` | no/undeclared | `{"type":"array"}` |
| `response 200 (application/json).failed_results[]` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).failed_results[].url` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).failed_results[].error` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).response_time` | no/undeclared | `{"type":"number","format":"float"}` |
| `response 200 (application/json).usage` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).request_id` | no/undeclared | `{"type":"string"}` |
| `response 429 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 header Retry-After` | no/undeclared | `{"$ref":"#/components/headers/RetryAfter"}` |
| `response 401 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 400 (application/json)/allOf/0` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 400 (application/json)/allOf/1` | no/undeclared | `{"type":"object"}` |
| `response 400 (application/json)/allOf/1.detail` | no/undeclared | `{"type":"object"}` |
| `response 400 (application/json)/allOf/1.detail.failed_results` | no/undeclared | `{"type":"array"}` |
| `response 400 (application/json)/allOf/1.detail.failed_results[]` | no/undeclared | `{"type":"object"}` |
| `response 400 (application/json)/allOf/1.detail.failed_results[].url` | no/undeclared | `{"type":"string"}` |
| `response 400 (application/json)/allOf/1.detail.failed_results[].error` | no/undeclared | `{"type":"string"}` |
| `response 432 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 433 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 500 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |

## POST /crawl

Origin: `https://api.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `body(application/json)` | yes | `{"type":"object"}` |
| `body(application/json).url` | yes | `{"type":"string"}` |
| `body(application/json).instructions` | no/undeclared | `{"type":"string"}` |
| `body(application/json).chunks_per_source` | no/undeclared | `{"type":"integer","default":3,"minimum":1,"maximum":5}` |
| `body(application/json).max_depth` | no/undeclared | `{"type":"integer","default":1,"minimum":1,"maximum":5}` |
| `body(application/json).max_breadth` | no/undeclared | `{"type":"integer","default":20,"minimum":1,"maximum":500}` |
| `body(application/json).limit` | no/undeclared | `{"type":"integer","default":50,"minimum":1}` |
| `body(application/json).select_paths` | no/undeclared | `{"type":"array","default":null}` |
| `body(application/json).select_paths[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).select_domains` | no/undeclared | `{"type":"array","default":null}` |
| `body(application/json).select_domains[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).exclude_paths` | no/undeclared | `{"type":"array","default":null}` |
| `body(application/json).exclude_paths[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).exclude_domains` | no/undeclared | `{"type":"array","default":null}` |
| `body(application/json).exclude_domains[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).allow_external` | no/undeclared | `{"type":"boolean","default":true}` |
| `body(application/json).include_images` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).extract_depth` | no/undeclared | `{"type":"string","default":"basic","enum":["basic","advanced"]}` |
| `body(application/json).format` | no/undeclared | `{"type":"string","default":"markdown","enum":["markdown","text"]}` |
| `body(application/json).include_favicon` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).timeout` | no/undeclared | `{"type":"number","default":150,"minimum":10,"maximum":150,"format":"float"}` |
| `body(application/json).include_usage` | no/undeclared | `{"type":"boolean","default":false}` |
| `response 200 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).base_url` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results` | no/undeclared | `{"type":"array"}` |
| `response 200 (application/json).results[]` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).results[].url` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].raw_content` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results[].favicon` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).response_time` | no/undeclared | `{"type":"number","format":"float"}` |
| `response 200 (application/json).usage` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).request_id` | no/undeclared | `{"type":"string"}` |
| `response 400 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 401 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 403 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 header Retry-After` | no/undeclared | `{"$ref":"#/components/headers/RetryAfter"}` |
| `response 432 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 433 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 500 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |

## POST /map

Origin: `https://api.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `body(application/json)` | yes | `{"type":"object"}` |
| `body(application/json).url` | yes | `{"type":"string"}` |
| `body(application/json).instructions` | no/undeclared | `{"type":"string","default":null}` |
| `body(application/json).max_depth` | no/undeclared | `{"type":"integer","default":1,"minimum":1,"maximum":5}` |
| `body(application/json).max_breadth` | no/undeclared | `{"type":"integer","default":20,"minimum":1,"maximum":500}` |
| `body(application/json).limit` | no/undeclared | `{"type":"integer","default":50,"minimum":1}` |
| `body(application/json).select_paths` | no/undeclared | `{"type":"array","default":null}` |
| `body(application/json).select_paths[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).select_domains` | no/undeclared | `{"type":"array","default":null}` |
| `body(application/json).select_domains[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).exclude_paths` | no/undeclared | `{"type":"array","default":null}` |
| `body(application/json).exclude_paths[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).exclude_domains` | no/undeclared | `{"type":"array","default":null}` |
| `body(application/json).exclude_domains[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).allow_external` | no/undeclared | `{"type":"boolean","default":true}` |
| `body(application/json).timeout` | no/undeclared | `{"type":"number","default":150,"minimum":10,"maximum":150,"format":"float"}` |
| `body(application/json).include_usage` | no/undeclared | `{"type":"boolean","default":false}` |
| `response 200 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).base_url` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).results` | no/undeclared | `{"type":"array"}` |
| `response 200 (application/json).results[]` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).response_time` | no/undeclared | `{"type":"number","format":"float"}` |
| `response 200 (application/json).usage` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).request_id` | no/undeclared | `{"type":"string"}` |
| `response 400 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 401 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 403 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 header Retry-After` | no/undeclared | `{"$ref":"#/components/headers/RetryAfter"}` |
| `response 432 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 433 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 500 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |

## POST /research

Origin: `https://api.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `body(application/json)` | yes | `{"type":"object"}` |
| `body(application/json).input` | yes | `{"type":"string"}` |
| `body(application/json).model` | no/undeclared | `{"type":"string","default":"auto","enum":["mini","pro","auto"]}` |
| `body(application/json).stream` | no/undeclared | `{"type":"boolean","default":false}` |
| `body(application/json).output_schema` | no/undeclared | `{"type":"object","default":null}` |
| `body(application/json).output_schema.properties` | no/undeclared | `{"type":"object","additionalProperties":{"type":"object","properties":{"type":{"type":"string","enum":["object","string","integer","number","array"]},"properties":{"type":"object"},"items":{"type":"object"}},"required":["type","description"]}}` |
| `body(application/json).output_schema.required` | no/undeclared | `{"type":"array"}` |
| `body(application/json).output_schema.required[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).citation_format` | no/undeclared | `{"type":"string","default":"numbered","enum":["numbered","mla","apa","chicago"]}` |
| `body(application/json).include_domains` | no/undeclared | `{"type":"array","default":[],"maxItems":20}` |
| `body(application/json).include_domains[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).exclude_domains` | no/undeclared | `{"type":"array","default":[],"maxItems":20}` |
| `body(application/json).exclude_domains[]` | no/undeclared | `{"type":"string"}` |
| `body(application/json).output_length` | no/undeclared | `{"type":"string","default":"standard","enum":["short","standard","long"]}` |
| `body(application/json).files` | no/undeclared | `{"type":"array","maxItems":5}` |
| `body(application/json).files[]` | no/undeclared | `{"type":"object"}` |
| `body(application/json).files[].name` | yes | `{"type":"string"}` |
| `body(application/json).files[].data` | yes | `{"type":"string"}` |
| `body(application/json).files[].type` | no/undeclared | `{"type":"string","default":"base64","enum":["base64"]}` |
| `response 201 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 201 (application/json).request_id` | yes | `{"type":"string"}` |
| `response 201 (application/json).created_at` | yes | `{"type":"string"}` |
| `response 201 (application/json).status` | yes | `{"type":"string"}` |
| `response 201 (application/json).input` | yes | `{"type":"string"}` |
| `response 201 (application/json).model` | yes | `{"type":"string"}` |
| `response 201 (application/json).response_time` | yes | `{"type":"integer"}` |
| `response 400 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 401 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 header Retry-After` | no/undeclared | `{"$ref":"#/components/headers/RetryAfter"}` |
| `response 432 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 433 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 500 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |

## GET /research/{request_id}

Origin: `https://api.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `path.request_id` | yes | `{"type":"string"}` |
| `query.include_usage` | no/undeclared | `{"type":"boolean","default":false}` |
| `response 202 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 202 (application/json).request_id` | yes | `{"type":"string"}` |
| `response 202 (application/json).status` | yes | `{"type":"string","enum":["pending","in_progress"]}` |
| `response 202 (application/json).response_time` | yes | `{"type":"integer"}` |
| `response 200 (application/json)` | no/undeclared | `{"discriminator":{"propertyName":"status","mapping":{"completed":"#/components/schemas/ResearchTaskCompleted","failed":"#/components/schemas/ResearchTaskFailed"}}}` |
| `response 200 (application/json)/oneOf/0` | no/undeclared | `{"$ref":"#/components/schemas/ResearchTaskCompleted"}` |
| `response 200 (application/json)/oneOf/1` | no/undeclared | `{"$ref":"#/components/schemas/ResearchTaskFailed"}` |
| `response 401 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 404 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 500 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |

## POST /feedback

Origin: `https://api.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `body(application/json)` | yes | `{"type":"object"}` |
| `body(application/json).request_id` | no/undeclared | `{"type":"string","maxLength":200}` |
| `body(application/json).session_id` | no/undeclared | `{"type":"string","maxLength":200}` |
| `body(application/json).agent_score/oneOf/0` | no/undeclared | `{"type":"number"}` |
| `body(application/json).agent_score/oneOf/1` | no/undeclared | `{"type":"string","maxLength":64}` |
| `body(application/json).human_score/oneOf/0` | no/undeclared | `{"type":"number"}` |
| `body(application/json).human_score/oneOf/1` | no/undeclared | `{"type":"string","maxLength":64}` |
| `body(application/json).extra_scores` | no/undeclared | `{"type":"array","maxItems":50}` |
| `body(application/json).extra_scores[]` | no/undeclared | `{"type":"object"}` |
| `body(application/json).extra_scores[].label` | yes | `{"type":"string","maxLength":64}` |
| `body(application/json).extra_scores[].value/oneOf/0` | no/undeclared | `{"type":"number"}` |
| `body(application/json).extra_scores[].value/oneOf/1` | no/undeclared | `{"type":"string","maxLength":64}` |
| `body(application/json).comment` | no/undeclared | `{"type":"string","maxLength":10000}` |
| `body(application/json).response_delivered` | no/undeclared | `{"type":"string","maxLength":50000}` |
| `body(application/json).used_ids` | no/undeclared | `{"type":"array","maxItems":100}` |
| `body(application/json).used_ids[]` | no/undeclared | `{"type":"string","maxLength":200}` |
| `body(application/json).used_urls` | no/undeclared | `{"type":"array","maxItems":100}` |
| `body(application/json).used_urls[]` | no/undeclared | `{"type":"string","maxLength":2000}` |
| `body(application/json).used_citations` | no/undeclared | `{"type":"array","maxItems":100}` |
| `body(application/json).used_citations[]` | no/undeclared | `{"type":"string","maxLength":2000}` |
| `body(application/json).urls_scores` | no/undeclared | `{"type":"array","maxItems":100}` |
| `body(application/json).urls_scores[]` | no/undeclared | `{"type":"object"}` |
| `body(application/json).urls_scores[].id` | no/undeclared | `{"type":"string","maxLength":200}` |
| `body(application/json).urls_scores[].url` | no/undeclared | `{"type":"string","maxLength":2000}` |
| `body(application/json).urls_scores[].agent_score/oneOf/0` | no/undeclared | `{"type":"number"}` |
| `body(application/json).urls_scores[].agent_score/oneOf/1` | no/undeclared | `{"type":"string","maxLength":64}` |
| `body(application/json).urls_scores[].scores` | no/undeclared | `{"type":"array","maxItems":20}` |
| `body(application/json).urls_scores[].scores[]` | no/undeclared | `{"type":"object"}` |
| `body(application/json).urls_scores[].scores[].label` | yes | `{"type":"string","maxLength":64}` |
| `body(application/json).urls_scores[].scores[].value/oneOf/0` | no/undeclared | `{"type":"number"}` |
| `body(application/json).urls_scores[].scores[].value/oneOf/1` | no/undeclared | `{"type":"string","maxLength":64}` |
| `body(application/json).urls_scores[].comment` | no/undeclared | `{"type":"string","maxLength":2000}` |
| `response 200 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).success` | no/undeclared | `{"type":"boolean"}` |
| `response 200 (application/json).feedback_id` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).response_time` | no/undeclared | `{"type":"number"}` |
| `response 400 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 400 (application/json).detail` | no/undeclared | `{"type":"object"}` |
| `response 400 (application/json).detail.error` | no/undeclared | `{"type":"string"}` |
| `response 401 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 401 (application/json).detail` | no/undeclared | `{"type":"object"}` |
| `response 401 (application/json).detail.error` | no/undeclared | `{"type":"string"}` |
| `response 413 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 413 (application/json).detail` | no/undeclared | `{"type":"object"}` |
| `response 413 (application/json).detail.error` | no/undeclared | `{"type":"string"}` |
| `response 422 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 422 (application/json).detail` | no/undeclared | `{"type":"object"}` |
| `response 422 (application/json).detail.error` | no/undeclared | `{"type":"string"}` |
| `response 500 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 500 (application/json).detail` | no/undeclared | `{"type":"object"}` |
| `response 500 (application/json).detail.error` | no/undeclared | `{"type":"string"}` |

## GET /usage

Origin: `https://api.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `header.X-Project-ID` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).key` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).key.usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).key.limit` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).key.search_usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).key.extract_usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).key.crawl_usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).key.map_usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).key.research_usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).account` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).account.current_plan` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).account.plan_usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).account.plan_limit` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).account.paygo_usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).account.paygo_limit` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).account.search_usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).account.extract_usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).account.crawl_usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).account.map_usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).account.research_usage` | no/undeclared | `{"type":"integer"}` |
| `response 401 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 header Retry-After` | no/undeclared | `{"$ref":"#/components/headers/RetryAfter"}` |

## POST /logs

Origin: `https://api.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `body(application/json)` | yes | `{"type":"object"}` |
| `body(application/json).limit` | no/undeclared | `{"type":"integer","default":10,"minimum":1,"maximum":10000}` |
| `body(application/json).start_date` | no/undeclared | `{"type":"string","format":"date"}` |
| `body(application/json).end_date` | no/undeclared | `{"type":"string","format":"date"}` |
| `body(application/json).endpoints` | no/undeclared | `{"type":"array"}` |
| `body(application/json).endpoints[]` | no/undeclared | `{"type":"string","enum":["search","extract","map","crawl","research"]}` |
| `body(application/json).project_id` | no/undeclared | `{"type":"string"}` |
| `body(application/json).filter_by_api_key` | no/undeclared | `{"type":"boolean","default":false}` |
| `response 200 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).logs` | no/undeclared | `{"type":"array"}` |
| `response 200 (application/json).logs[]` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).logs[].timestamp` | no/undeclared | `{"type":"string","format":"date-time"}` |
| `response 200 (application/json).logs[].endpoint` | no/undeclared | `{"type":"string","enum":["search","extract","map","crawl","research"]}` |
| `response 200 (application/json).logs[].depth` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).logs[].response_time` | no/undeclared | `{"type":"number"}` |
| `response 200 (application/json).logs[].credits` | no/undeclared | `{"type":"number"}` |
| `response 200 (application/json).logs[].api_key` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).logs[].request_id` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).count` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).response_time` | no/undeclared | `{"type":"number"}` |
| `response 200 (application/json).request_id` | no/undeclared | `{"type":"string"}` |
| `response 400 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 401 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 403 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 504 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |

## POST /org-usage

Origin: `https://api.tavily.com/`; security `[{"ownerBearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `body(application/json)` | yes | `{"type":"object"}` |
| `body(application/json).organization_name` | yes | `{"type":"string"}` |
| `body(application/json).start_date` | no/undeclared | `{"type":"string","format":"date"}` |
| `body(application/json).end_date` | no/undeclared | `{"type":"string","format":"date"}` |
| `body(application/json).project_id` | no/undeclared | `{"type":"string"}` |
| `body(application/json).depth` | no/undeclared | `{"type":"string","enum":["basic","advanced","fast","pro","mini","auto","ultra-fast"]}` |
| `response 200 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).organization` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).organization.name` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).organization.filters` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).organization.filters.start_date` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).organization.filters.end_date` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).organization.filters.project_id` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).organization.filters.depth` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).totals` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).totals.usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).totals.paygo_cost_usd` | no/undeclared | `{"type":"number"}` |
| `response 200 (application/json).totals.request_count` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).totals.by_type` | no/undeclared | `{"$ref":"#/components/schemas/UsageByType"}` |
| `response 200 (application/json).keys` | no/undeclared | `{"type":"array"}` |
| `response 200 (application/json).keys[]` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).keys[].key` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).keys[].name` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).keys[].usage` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).keys[].paygo_cost_usd` | no/undeclared | `{"type":"number"}` |
| `response 200 (application/json).keys[].request_count` | no/undeclared | `{"type":"integer"}` |
| `response 200 (application/json).keys[].by_type` | no/undeclared | `{"$ref":"#/components/schemas/UsageByType"}` |
| `response 400 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 401 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 403 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 404 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 422 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 429 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 500 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |
| `response 504 (application/json)` | no/undeclared | `{"$ref":"#/components/schemas/ApiError"}` |

## Component ResearchTaskCompleted

| Field | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `ResearchTaskCompleted` | no/undeclared | `{"type":"object"}` |
| `ResearchTaskCompleted.request_id` | yes | `{"type":"string"}` |
| `ResearchTaskCompleted.created_at` | yes | `{"type":"string"}` |
| `ResearchTaskCompleted.status` | yes | `{"type":"string","enum":["completed"]}` |
| `ResearchTaskCompleted.content/oneOf/0` | no/undeclared | `{"type":"string"}` |
| `ResearchTaskCompleted.content/oneOf/1` | no/undeclared | `{"type":"object"}` |
| `ResearchTaskCompleted.sources` | yes | `{"type":"array"}` |
| `ResearchTaskCompleted.sources[]` | no/undeclared | `{"type":"object"}` |
| `ResearchTaskCompleted.sources[].title` | no/undeclared | `{"type":"string"}` |
| `ResearchTaskCompleted.sources[].url` | no/undeclared | `{"type":"string","format":"uri"}` |
| `ResearchTaskCompleted.sources[].favicon` | no/undeclared | `{"type":"string","format":"uri"}` |
| `ResearchTaskCompleted.response_time` | yes | `{"type":"integer"}` |
| `ResearchTaskCompleted.usage` | no/undeclared | `{"type":"object"}` |

## Component ResearchTaskFailed

| Field | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `ResearchTaskFailed` | no/undeclared | `{"type":"object"}` |
| `ResearchTaskFailed.request_id` | yes | `{"type":"string"}` |
| `ResearchTaskFailed.status` | yes | `{"type":"string","enum":["failed"]}` |
| `ResearchTaskFailed.response_time` | yes | `{"type":"integer"}` |
| `ResearchTaskFailed.usage` | no/undeclared | `{"type":"object"}` |

## Component UsageMetrics

| Field | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `UsageMetrics` | no/undeclared | `{"type":"object"}` |
| `UsageMetrics.usage` | no/undeclared | `{"type":"integer"}` |
| `UsageMetrics.paygo_cost_usd` | no/undeclared | `{"type":"number"}` |
| `UsageMetrics.request_count` | no/undeclared | `{"type":"integer"}` |

## Component UsageByType

| Field | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `UsageByType` | no/undeclared | `{"type":"object"}` |
| `UsageByType.search` | no/undeclared | `{"$ref":"#/components/schemas/UsageMetrics"}` |
| `UsageByType.crawl` | no/undeclared | `{"$ref":"#/components/schemas/UsageMetrics"}` |
| `UsageByType.extract` | no/undeclared | `{"$ref":"#/components/schemas/UsageMetrics"}` |
| `UsageByType.map` | no/undeclared | `{"$ref":"#/components/schemas/UsageMetrics"}` |
| `UsageByType.research` | no/undeclared | `{"$ref":"#/components/schemas/UsageMetrics"}` |

## Component ApiError

| Field | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `ApiError` | no/undeclared | `{"type":"object"}` |
| `ApiError.detail` | no/undeclared | `{"type":"object"}` |
| `ApiError.detail.error` | no/undeclared | `{"type":"string"}` |

## Component ValidationError

| Field | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `ValidationError` | no/undeclared | `{"type":"object"}` |
| `ValidationError.detail` | no/undeclared | `{"type":"array"}` |
| `ValidationError.detail[]` | no/undeclared | `{"type":"object"}` |
| `ValidationError.detail[].loc` | no/undeclared | `{"type":"array"}` |
| `ValidationError.detail[].loc[]/oneOf/0` | no/undeclared | `{"type":"string"}` |
| `ValidationError.detail[].loc[]/oneOf/1` | no/undeclared | `{"type":"integer"}` |
| `ValidationError.detail[].msg` | no/undeclared | `{"type":"string"}` |
| `ValidationError.detail[].type` | no/undeclared | `{"type":"string"}` |
| `ValidationError.detail[].ctx` | no/undeclared | `{"type":"object"}` |

## POST /generate-keys

Origin: `https://api-key-generator.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `body(application/json)` | yes | `{"type":"object"}` |
| `body(application/json).permission_level` | yes | `{"type":"string","enum":["admin","user"]}` |
| `body(application/json).name` | no/undeclared | `{"type":"string"}` |
| `body(application/json).scope` | no/undeclared | `{"type":"array"}` |
| `body(application/json).scope[]` | no/undeclared | `{"type":"string","enum":["api:generate_keys"]}` |
| `body(application/json).key_type` | no/undeclared | `{"type":"string","default":"development","enum":["development","production"]}` |
| `body(application/json).key_limit` | no/undeclared | `{"type":"integer","default":200,"minimum":1,"maximum":100000}` |
| `body(application/json).ttl_hours` | no/undeclared | `{"type":"integer","default":10,"minimum":1,"maximum":8760}` |
| `body(application/json).count` | no/undeclared | `{"type":"integer","default":1,"minimum":1,"maximum":200}` |
| `response 200 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).keys` | no/undeclared | `{"type":"array"}` |
| `response 200 (application/json).keys[]` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).expires_at` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).created` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).message` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).request_id` | no/undeclared | `{"type":"string"}` |

## POST /deactivate-keys

Origin: `https://api-key-generator.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `body(application/json)` | no/undeclared | `{"type":"object"}` |
| `body(application/json).request_id` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).message` | no/undeclared | `{"type":"string"}` |

## GET /key-info

Origin: `https://api-key-generator.tavily.com/`; security `[{"bearerAuth": []}]`.

| Field / location | Required | Declared shape / default / constraints |
| --- | --- | --- |
| `response 200 (application/json)` | no/undeclared | `{"type":"object"}` |
| `response 200 (application/json).name` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).created` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).expires_at` | no/undeclared | `{"type":"string"}` |
| `response 200 (application/json).key_type` | no/undeclared | `{"type":"string","enum":["development","production"]}` |
| `response 200 (application/json).status` | no/undeclared | `{"type":"string","enum":["active","deactivated"]}` |

