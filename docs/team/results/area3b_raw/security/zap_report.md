# ZAP Scanning Report

ZAP by [Checkmarx](https://checkmarx.com/).


## Summary of Alerts

| Risk Level | Number of Alerts |
| --- | --- |
| High | 0 |
| Medium | 5 |
| Low | 5 |
| Informational | 5 |




## Insights

| Level | Reason | Site | Description | Statistic |
| --- | --- | --- | --- | --- |
| Low | Warning |  | ZAP errors logged - see the zap.log file for details | 1    |
| Low | Warning |  | ZAP warnings logged - see the zap.log file for details | 82    |
| Info | Informational | http://localhost:5181 | Percentage of responses with status code 1xx | 1 % |
| Info | Informational | http://localhost:5181 | Percentage of responses with status code 2xx | 99 % |
| Info | Informational | http://localhost:5181 | Percentage of responses with status code 3xx | 1 % |
| Info | Informational | http://localhost:5181 | Percentage of endpoints with content type text/html | 1 % |
| Info | Informational | http://localhost:5181 | Percentage of endpoints with content type text/javascript | 99 % |
| Info | Informational | http://localhost:5181 | Percentage of endpoints with method GET | 99 % |
| Info | Informational | http://localhost:5181 | Count of total endpoints | 4,498    |
| Info | Informational | http://localhost:5181 | Percentage of slow responses | 2 % |
| Info | Informational | http://localhost:8000 | Percentage of responses with status code 2xx | 81 % |
| Info | Informational | http://localhost:8000 | Percentage of responses with status code 4xx | 18 % |
| Info | Informational | http://localhost:8000 | Percentage of endpoints with content type application/json | 88 % |
| Info | Informational | http://localhost:8000 | Percentage of endpoints with content type text/html | 11 % |
| Info | Informational | http://localhost:8000 | Percentage of endpoints with method DELETE | 38 % |
| Info | Informational | http://localhost:8000 | Percentage of endpoints with method GET | 27 % |
| Info | Informational | http://localhost:8000 | Percentage of endpoints with method OPTIONS | 5 % |
| Info | Informational | http://localhost:8000 | Percentage of endpoints with method PATCH | 5 % |
| Info | Informational | http://localhost:8000 | Percentage of endpoints with method POST | 22 % |
| Info | Informational | http://localhost:8000 | Count of total endpoints | 18    |
| Info | Informational | http://localhost:8000 | Percentage of slow responses | 70 % |







## Alerts

| Name | Risk Level | Number of Instances |
| --- | --- | --- |
| Absence of Anti-CSRF Tokens | Medium | Systemic |
| Content Security Policy (CSP) Header Not Set | Medium | Systemic |
| Cross-Domain Misconfiguration | Medium | 1 |
| Missing Anti-clickjacking Header | Medium | Systemic |
| Sub Resource Integrity Attribute Missing | Medium | Systemic |
| Cross-Domain JavaScript Source File Inclusion | Low | Systemic |
| Private IP Disclosure | Low | 1 |
| Server Leaks Version Information via "Server" HTTP Response Header Field | Low | Systemic |
| Timestamp Disclosure - Unix | Low | 1 |
| X-Content-Type-Options Header Missing | Low | Systemic |
| Cookie Poisoning | Informational | 1 |
| Information Disclosure - Sensitive Information in URL | Informational | 3 |
| Information Disclosure - Suspicious Comments | Informational | 147 |
| Session Management Response Identified | Informational | 4 |
| User Controllable HTML Element Attribute (Potential XSS) | Informational | 7 |




## Alert Detail



### [ Absence of Anti-CSRF Tokens ](https://www.zaproxy.org/docs/alerts/10202/)



##### Medium (Low)

### Description

No Anti-CSRF tokens were found in a HTML submission form.
A cross-site request forgery is an attack that involves forcing a victim to send an HTTP request to a target destination without their knowledge or intent in order to perform an action as the victim. The underlying cause is application functionality using predictable URL/form actions in a repeatable way. The nature of the attack is that CSRF exploits the trust that a web site has for a user. By contrast, cross-site scripting (XSS) exploits the trust that a user has for a web site. Like XSS, CSRF attacks are not necessarily cross-site, but they can be. Cross-site request forgery is also known as CSRF, XSRF, one-click attack, session riding, confused deputy, and sea surf.

CSRF attacks are effective in a number of situations, including:
    * The victim has an active session on the target site.
    * The victim is authenticated via HTTP auth on the target site.
    * The victim is on the same local network as the target site.

CSRF has primarily been used to perform an action against a target site using the victim's privileges, but recent techniques have been discovered to disclose information by gaining access to the response. The risk of information disclosure is dramatically increased when the target site is vulnerable to XSS, because XSS can be used as a platform for CSRF, allowing the attack to operate within the bounds of the same-origin policy.

* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<form method="POST" action="?/convert" class="svelte-7rdy29">`
  * Other Info: `No known Anti-CSRF token [anticsrf, CSRFToken, __RequestVerificationToken, csrfmiddlewaretoken, authenticity_token, OWASP_CSRFTOKEN, anoncsrf, csrf_token, _csrf, _csrfSecret, __csrf_magic, CSRF, _token, _csrf_token, _csrfToken] was found in the following HTML form: [Form 1: "" ].`
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<form method="POST" action="?/note" enctype="multipart/form-data" class="note-form svelte-7rdy29">`
  * Other Info: `No known Anti-CSRF token [anticsrf, CSRFToken, __RequestVerificationToken, csrfmiddlewaretoken, authenticity_token, OWASP_CSRFTOKEN, anoncsrf, csrf_token, _csrf, _csrfSecret, __csrf_magic, CSRF, _token, _csrf_token, _csrfToken] was found in the following HTML form: [Form 2: "attachment" ].`
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<form class="v2-form svelte-ssb9g2" method="POST" action="?/save" novalidate="">`
  * Other Info: `No known Anti-CSRF token [anticsrf, CSRFToken, __RequestVerificationToken, csrfmiddlewaretoken, authenticity_token, OWASP_CSRFTOKEN, anoncsrf, csrf_token, _csrf, _csrfSecret, __csrf_magic, CSRF, _token, _csrf_token, _csrfToken] was found in the following HTML form: [Form 1: "assigned_to_original" "cf__rendered" "f-amount" "f-company" "f-email" "f-first" "f-jobtitle" "f-last" "f-phone" "f-source-detail" "f-source-ref" "f-website" ].`
* URL: http://localhost:5181/leads/new
  * Node Name: `http://localhost:5181/leads/new`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<form class="v2-form svelte-1l9ofd4" method="POST" action="?/create" novalidate="">`
  * Other Info: `No known Anti-CSRF token [anticsrf, CSRFToken, __RequestVerificationToken, csrfmiddlewaretoken, authenticity_token, OWASP_CSRFTOKEN, anoncsrf, csrf_token, _csrf, _csrfSecret, __csrf_magic, CSRF, _token, _csrf_token, _csrfToken] was found in the following HTML form: [Form 1: "cf__rendered" "f-amount" "f-company" "f-email" "f-first" "f-jobtitle" "f-last" "f-phone" "f-source-detail" "f-source-ref" "f-website" ].`
* URL: http://localhost:5181/login
  * Node Name: `http://localhost:5181/login`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<form method="POST" style="display:flex;flex-direction:column;gap:9px">`
  * Other Info: `No known Anti-CSRF token [anticsrf, CSRFToken, __RequestVerificationToken, csrfmiddlewaretoken, authenticity_token, OWASP_CSRFTOKEN, anoncsrf, csrf_token, _csrf, _csrfSecret, __csrf_magic, CSRF, _token, _csrf_token, _csrfToken] was found in the following HTML form: [Form 1: "email" ].`

Instances: Systemic


### Solution

Phase: Architecture and Design
Use a vetted library or framework that does not allow this weakness to occur or provides constructs that make this weakness easier to avoid.
For example, use anti-CSRF packages such as the OWASP CSRFGuard.

Phase: Implementation
Ensure that your application is free of cross-site scripting issues, because most CSRF defenses can be bypassed using attacker-controlled script.

Phase: Architecture and Design
Generate a unique nonce for each form, place the nonce into the form, and verify the nonce upon receipt of the form. Be sure that the nonce is not predictable (CWE-330).
Note that this can be bypassed using XSS.

Identify especially dangerous operations. When the user performs a dangerous operation, send a separate confirmation request to ensure that the user intended to perform that operation.
Note that this can be bypassed using XSS.

Use the ESAPI Session Management control.
This control includes a component for CSRF.

Do not use the GET method for any request that triggers a state change.

Phase: Implementation
Check the HTTP Referer header to see if the request originated from an expected page. This could break legitimate functionality, because users or proxies may have disabled sending the Referer for privacy reasons.

### Reference


* [ https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html ](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)
* [ https://cwe.mitre.org/data/definitions/352.html ](https://cwe.mitre.org/data/definitions/352.html)


#### CWE Id: [ 352 ](https://cwe.mitre.org/data/definitions/352.html)


#### WASC Id: 9

#### Source ID: 3

### [ Content Security Policy (CSP) Header Not Set ](https://www.zaproxy.org/docs/alerts/10038/)



##### Medium (High)

### Description

Content Security Policy (CSP) is an added layer of security that helps to detect and mitigate certain types of attacks, including Cross Site Scripting (XSS) and data injection attacks. These attacks are used for everything from data theft to site defacement or distribution of malware. CSP provides a set of standard HTTP headers that allow website owners to declare approved sources of content that browsers should be allowed to load on that page — covered types are JavaScript, CSS, HTML frames, fonts, images and embeddable objects such as Java applets, ActiveX, audio and video files.

* URL: http://localhost:5181/leads/0faa2dd2-6da5-4d1e-a80a-4e813b36824a
  * Node Name: `http://localhost:5181/leads/0faa2dd2-6da5-4d1e-a80a-4e813b36824a`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://localhost:5181/leads/new
  * Node Name: `http://localhost:5181/leads/new`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://localhost:5181/login
  * Node Name: `http://localhost:5181/login`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://localhost:8000/healthz/
  * Node Name: `http://localhost:8000/healthz/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://localhost:8000/api/leads/
  * Node Name: `http://localhost:8000/api/leads/`
  * Method: `OPTIONS`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``
  * Other Info: ``

Instances: Systemic


### Solution

Ensure that your web server, application server, load balancer, etc. is configured to set the Content-Security-Policy header.

### Reference


* [ https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP ](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CSP)
* [ https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html ](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html)
* [ https://www.w3.org/TR/CSP/ ](https://www.w3.org/TR/CSP/)
* [ https://w3c.github.io/webappsec-csp/ ](https://w3c.github.io/webappsec-csp/)
* [ https://web.dev/articles/csp ](https://web.dev/articles/csp)
* [ https://caniuse.com/#feat=contentsecuritypolicy ](https://caniuse.com/#feat=contentsecuritypolicy)
* [ https://content-security-policy.com/ ](https://content-security-policy.com/)


#### CWE Id: [ 693 ](https://cwe.mitre.org/data/definitions/693.html)


#### WASC Id: 15

#### Source ID: 3

### [ Cross-Domain Misconfiguration ](https://www.zaproxy.org/docs/alerts/10098/)



##### Medium (Medium)

### Description

Web browser data loading may be possible, due to a Cross Origin Resource Sharing (CORS) misconfiguration on the web server.

* URL: http://localhost:8000/api/leads/
  * Node Name: `http://localhost:8000/api/leads/`
  * Method: `OPTIONS`
  * Parameter: ``
  * Attack: ``
  * Evidence: `access-control-allow-origin: *`
  * Other Info: `The CORS misconfiguration on the web server permits cross-domain read requests from arbitrary third party domains, using unauthenticated APIs on this domain. Web browser implementations do not permit arbitrary third parties to read the response from authenticated APIs, however. This reduces the risk somewhat. This misconfiguration could be used by an attacker to access data that is available in an unauthenticated manner, but which uses some other form of security, such as IP address white-listing.`


Instances: 1

### Solution

Ensure that sensitive data is not available in an unauthenticated manner (using IP address white-listing, for instance).
Configure the "Access-Control-Allow-Origin" HTTP header to a more restrictive set of domains, or remove all CORS headers entirely, to allow the web browser to enforce the Same Origin Policy (SOP) in a more restrictive manner.

### Reference


* [ https://vulncat.fortify.com/en/detail?category=HTML5&subcategory=Overly%20Permissive%20CORS%20Policy ](https://vulncat.fortify.com/en/detail?category=HTML5&subcategory=Overly%20Permissive%20CORS%20Policy)


#### CWE Id: [ 264 ](https://cwe.mitre.org/data/definitions/264.html)


#### WASC Id: 14

#### Source ID: 3

### [ Missing Anti-clickjacking Header ](https://www.zaproxy.org/docs/alerts/10020/)



##### Medium (Medium)

### Description

The response does not protect against 'ClickJacking' attacks. It should include either Content-Security-Policy with 'frame-ancestors' directive or X-Frame-Options.

* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213`
  * Method: `GET`
  * Parameter: `x-frame-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit`
  * Method: `GET`
  * Parameter: `x-frame-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://localhost:5181/leads/new
  * Node Name: `http://localhost:5181/leads/new`
  * Method: `GET`
  * Parameter: `x-frame-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://localhost:5181/login
  * Node Name: `http://localhost:5181/login`
  * Method: `GET`
  * Parameter: `x-frame-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit%3F/save
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit (/save)(assigned_to,assigned_to_original,cf__rendered,company_name,description,email,first_name,industry,job_title,last_name,opportunity_amount,phone,source,source_detail,source_ref,status,website)`
  * Method: `POST`
  * Parameter: `x-frame-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: ``

Instances: Systemic


### Solution

Modern Web browsers support the Content-Security-Policy and X-Frame-Options HTTP headers. Ensure one of them is set on all web pages returned by your site/app.
If you expect the page to be framed only by pages on your server (e.g. it's part of a FRAMESET) then you'll want to use SAMEORIGIN, otherwise if you never expect the page to be framed, you should use DENY. Alternatively consider implementing Content Security Policy's "frame-ancestors" directive.

### Reference


* [ https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Frame-Options ](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Frame-Options)


#### CWE Id: [ 1021 ](https://cwe.mitre.org/data/definitions/1021.html)


#### WASC Id: 15

#### Source ID: 3

### [ Sub Resource Integrity Attribute Missing ](https://www.zaproxy.org/docs/alerts/90003/)



##### Medium (High)

### Description

The integrity attribute is missing on a script or link tag served by an external server. The integrity tag prevents an attacker who have gained access to this server from injecting a malicious content.

* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<link
      href="https://fonts.googleapis.com/css2?family=Geist:wght@100..900&family=Geist+Mono:wght@100..900&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap"
      rel="stylesheet"
    />`
  * Other Info: ``
* URL: http://localhost:5181/leads/new
  * Node Name: `http://localhost:5181/leads/new`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<link
      href="https://fonts.googleapis.com/css2?family=Geist:wght@100..900&family=Geist+Mono:wght@100..900&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap"
      rel="stylesheet"
    />`
  * Other Info: ``
* URL: http://localhost:5181/leads/new
  * Node Name: `http://localhost:5181/leads/new`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<script async src="https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN"></script>`
  * Other Info: ``
* URL: http://localhost:5181/login
  * Node Name: `http://localhost:5181/login`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<link
      href="https://fonts.googleapis.com/css2?family=Geist:wght@100..900&family=Geist+Mono:wght@100..900&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap"
      rel="stylesheet"
    />`
  * Other Info: ``
* URL: http://localhost:5181/login
  * Node Name: `http://localhost:5181/login`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `<script async src="https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN"></script>`
  * Other Info: ``

Instances: Systemic


### Solution

Provide a valid integrity attribute to the tag.

### Reference


* [ https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Subresource_Integrity ](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Subresource_Integrity)


#### CWE Id: [ 345 ](https://cwe.mitre.org/data/definitions/345.html)


#### WASC Id: 15

#### Source ID: 3

### [ Cross-Domain JavaScript Source File Inclusion ](https://www.zaproxy.org/docs/alerts/10017/)



##### Low (Medium)

### Description

The page includes one or more script files from a third-party domain.

* URL: http://localhost:5181/leads/0faa2dd2-6da5-4d1e-a80a-4e813b36824a
  * Node Name: `http://localhost:5181/leads/0faa2dd2-6da5-4d1e-a80a-4e813b36824a`
  * Method: `GET`
  * Parameter: `https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN`
  * Attack: ``
  * Evidence: `<script async src="https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN"></script>`
  * Other Info: ``
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213`
  * Method: `GET`
  * Parameter: `https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN`
  * Attack: ``
  * Evidence: `<script async src="https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN"></script>`
  * Other Info: ``
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit`
  * Method: `GET`
  * Parameter: `https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN`
  * Attack: ``
  * Evidence: `<script async src="https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN"></script>`
  * Other Info: ``
* URL: http://localhost:5181/leads/new
  * Node Name: `http://localhost:5181/leads/new`
  * Method: `GET`
  * Parameter: `https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN`
  * Attack: ``
  * Evidence: `<script async src="https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN"></script>`
  * Other Info: ``
* URL: http://localhost:5181/login
  * Node Name: `http://localhost:5181/login`
  * Method: `GET`
  * Parameter: `https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN`
  * Attack: ``
  * Evidence: `<script async src="https://www.googletagmanager.com/gtag/js?id=G-JNWHD22PPN"></script>`
  * Other Info: ``

Instances: Systemic


### Solution

Ensure JavaScript source files are loaded from only trusted sources, and the sources can't be controlled by end users of the application.

### Reference



#### CWE Id: [ 829 ](https://cwe.mitre.org/data/definitions/829.html)


#### WASC Id: 15

#### Source ID: 3

### [ Private IP Disclosure ](https://www.zaproxy.org/docs/alerts/2/)



##### Low (Medium)

### Description

A private IP (such as 10.x.x.x, 172.x.x.x, 192.168.x.x) or an Amazon EC2 private hostname (for example, ip-10-0-56-78) has been found in the HTTP response body. This information might be helpful for further attacks targeting internal systems.

* URL: http://localhost:5181/node_modules/.pnpm/@sentry+conventions@0.27.0/node_modules/@sentry/conventions/dist/attributes.mjs%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry conventions@0.27.0/node_modules/@sentry/conventions/dist/attributes.mjs (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `10.1.2.80`
  * Other Info: `10.1.2.80
10.1.2.80
10.1.2.80
192.168.0.1
192.168.0.1
192.168.0.1
192.168.1.1
`


Instances: 1

### Solution

Remove the private IP address from the HTTP response body. For comments, use JSP/ASP/PHP comment instead of HTML/JavaScript comment which can be seen by client browsers.

### Reference


* [ https://datatracker.ietf.org/doc/html/rfc1918 ](https://datatracker.ietf.org/doc/html/rfc1918)


#### CWE Id: [ 497 ](https://cwe.mitre.org/data/definitions/497.html)


#### WASC Id: 13

#### Source ID: 3

### [ Server Leaks Version Information via "Server" HTTP Response Header Field ](https://www.zaproxy.org/docs/alerts/10036/)



##### Low (High)

### Description

The web/application server is leaking version information via the "Server" HTTP response header. Access to such information may facilitate attackers identifying other vulnerabilities your web/application server is subject to.

* URL: http://localhost:8000/api/leads/f1ba9d58-9026-48ea-b31a-025088aab213/
  * Node Name: `http://localhost:8000/api/leads/f1ba9d58-9026-48ea-b31a-025088aab213/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `WSGIServer/0.2 CPython/3.12.16`
  * Other Info: ``
* URL: http://localhost:8000/healthz/
  * Node Name: `http://localhost:8000/healthz/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `WSGIServer/0.2 CPython/3.12.16`
  * Other Info: ``
* URL: http://localhost:8000/api/leads/f1ba9d58-9026-48ea-b31a-025088aab213/
  * Node Name: `http://localhost:8000/api/leads/f1ba9d58-9026-48ea-b31a-025088aab213/ ()({status})`
  * Method: `PATCH`
  * Parameter: ``
  * Attack: ``
  * Evidence: `WSGIServer/0.2 CPython/3.12.16`
  * Other Info: ``
* URL: http://localhost:8000/api/leads/
  * Node Name: `http://localhost:8000/api/leads/ ()({first_name,last_name,email,company_name,status,assigned_to:[]})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `WSGIServer/0.2 CPython/3.12.16`
  * Other Info: ``
* URL: http://localhost:8000/api/leads/
  * Node Name: `http://localhost:8000/api/leads/ ()({first_name,last_name,email,company_name,status})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `WSGIServer/0.2 CPython/3.12.16`
  * Other Info: ``

Instances: Systemic


### Solution

Ensure that your web server, application server, load balancer, etc. is configured to suppress the "Server" header or provide generic details.

### Reference


* [ https://httpd.apache.org/docs/current/mod/core.html#servertokens ](https://httpd.apache.org/docs/current/mod/core.html#servertokens)
* [ https://learn.microsoft.com/en-us/previous-versions/msp-n-p/ff648552(v=pandp.10) ](https://learn.microsoft.com/en-us/previous-versions/msp-n-p/ff648552(v=pandp.10))
* [ https://www.troyhunt.com/shhh-dont-let-your-response-headers/ ](https://www.troyhunt.com/shhh-dont-let-your-response-headers/)


#### CWE Id: [ 497 ](https://cwe.mitre.org/data/definitions/497.html)


#### WASC Id: 13

#### Source ID: 3

### [ Timestamp Disclosure - Unix ](https://www.zaproxy.org/docs/alerts/10096/)



##### Low (Low)

### Description

A timestamp was disclosed by the application/web server. - Unix

* URL: http://localhost:5181/node_modules/.pnpm/@sentry+conventions@0.27.0/node_modules/@sentry/conventions/dist/attributes.mjs%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry conventions@0.27.0/node_modules/@sentry/conventions/dist/attributes.mjs (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `1732847252`
  * Other Info: `1732847252, which evaluates to: 2024-11-29 02:27:32.`


Instances: 1

### Solution

Manually confirm that the timestamp data is not sensitive, and that the data cannot be aggregated to disclose exploitable patterns.

### Reference


* [ https://cwe.mitre.org/data/definitions/200.html ](https://cwe.mitre.org/data/definitions/200.html)


#### CWE Id: [ 497 ](https://cwe.mitre.org/data/definitions/497.html)


#### WASC Id: 13

#### Source ID: 3

### [ X-Content-Type-Options Header Missing ](https://www.zaproxy.org/docs/alerts/10021/)



##### Low (Medium)

### Description

The Anti-MIME-Sniffing header X-Content-Type-Options was not set to 'nosniff'. This allows older versions of Internet Explorer and Chrome to perform MIME-sniffing on the response body, potentially causing the response body to be interpreted and displayed as a content type other than the declared content type. Current (early 2014) and legacy versions of Firefox will use the declared content type (if one is set), rather than performing MIME-sniffing.

* URL: http://localhost:5181/leads/new
  * Node Name: `http://localhost:5181/leads/new`
  * Method: `GET`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`
* URL: http://localhost:5181/login
  * Node Name: `http://localhost:5181/login`
  * Method: `GET`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/entry.js
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/entry.js`
  * Method: `GET`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/payload.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/payload.js (v)`
  * Method: `GET`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`
* URL: http://localhost:5181/node_modules/.pnpm/vite@8.3.4_@types+node@26.6.5_jiti@2.7.0/node_modules/vite/dist/client/env.mjs
  * Node Name: `http://localhost:5181/node_modules/.pnpm/vite@8.3.4_@types node@26.6.5_jiti@2.7.0/node_modules/vite/dist/client/env.mjs`
  * Method: `GET`
  * Parameter: `x-content-type-options`
  * Attack: ``
  * Evidence: ``
  * Other Info: `This issue still applies to error type pages (401, 403, 500, etc.) as those pages are often still affected by injection issues, in which case there is still concern for browsers sniffing pages away from their actual content type.
At "High" threshold this scan rule will not alert on client or server error responses.`

Instances: Systemic


### Solution

Ensure that the application/web server sets the Content-Type header appropriately, and that it sets the X-Content-Type-Options header to 'nosniff' for all web pages.
If possible, ensure that the end user uses a standards-compliant and modern web browser that does not perform MIME-sniffing at all, or that can be directed by the web application/web server to not perform MIME-sniffing.

### Reference


* [ https://learn.microsoft.com/en-us/previous-versions/windows/internet-explorer/ie-developer/compatibility/gg622941(v=vs.85) ](https://learn.microsoft.com/en-us/previous-versions/windows/internet-explorer/ie-developer/compatibility/gg622941(v=vs.85))
* [ https://owasp.org/www-community/Security_Headers ](https://owasp.org/www-community/Security_Headers)


#### CWE Id: [ 693 ](https://cwe.mitre.org/data/definitions/693.html)


#### WASC Id: 15

#### Source ID: 3

### [ Cookie Poisoning ](https://www.zaproxy.org/docs/alerts/10029/)



##### Informational (Low)

### Description

This check looks at user-supplied input in query string parameters and POST data to identify where cookie parameters might be controlled. This is called a cookie poisoning attack, and becomes exploitable when an attacker can manipulate the cookie in various ways. In some cases this will not be exploitable, however, allowing URL parameters to set cookie values is generally considered a bug.

* URL: http://localhost:5181/org%3F/selectOrg
  * Node Name: `http://localhost:5181/org (/selectOrg)(org_id,org_name)`
  * Method: `POST`
  * Parameter: `org_id`
  * Attack: ``
  * Evidence: ``
  * Other Info: `An attacker may be able to poison cookie values through POST parameters. To test if this is a more serious issue, you should try resending that request as a GET, with the POST parameter included as a query string parameter. For example: https://nottrusted.com/page?value=maliciousInput.

This was identified at:

http://localhost:5181/org?/selectOrg

User-input was found in the following cookie:
org=f3d0101b-66c1-4cff-806d-6de8ad428684; Max-Age=31536000; Path=/; HttpOnly; SameSite=Strict

The user input was:
org_id=f3d0101b-66c1-4cff-806d-6de8ad428684`


Instances: 1

### Solution

Do not allow user input to control cookie names and values. If some query string parameters must be set in cookie values, be sure to filter out semicolon's that can serve as name/value pair delimiters.

### Reference


* [ https://en.wikipedia.org/wiki/HTTP_cookie ](https://en.wikipedia.org/wiki/HTTP_cookie)
* [ https://cwe.mitre.org/data/definitions/565.html ](https://cwe.mitre.org/data/definitions/565.html)


#### CWE Id: [ 565 ](https://cwe.mitre.org/data/definitions/565.html)


#### WASC Id: 20

#### Source ID: 3

### [ Information Disclosure - Sensitive Information in URL ](https://www.zaproxy.org/docs/alerts/10024/)



##### Informational (Medium)

### Description

The request appeared to contain sensitive information leaked in the URL. This can violate PCI and most organizational compliance policies. You can configure the list of strings for this check to add or remove values specific to your environment.

* URL: http://localhost:5181/%3Ftoken=4lwWvaD-4GPT
  * Node Name: `http://localhost:5181/ (token)`
  * Method: `GET`
  * Parameter: `token`
  * Attack: ``
  * Evidence: `token`
  * Other Info: `The URL contains potentially sensitive information. The following string was found via the pattern: token
token`
* URL: http://localhost:5181/login/verify%3Ftoken=d5bf89b4ee1193066418424b252036a277845aa379070e05130b080277f0a99c
  * Node Name: `http://localhost:5181/login/verify (token)`
  * Method: `GET`
  * Parameter: `token`
  * Attack: ``
  * Evidence: `token`
  * Other Info: `The URL contains potentially sensitive information. The following string was found via the pattern: token
token`
* URL: http://localhost:5181/login/verify%3Ftoken=d5bf89b4ee1193066418424b252036a277845aa379070e05130b080277f0a99c
  * Node Name: `http://localhost:5181/login/verify (token)`
  * Method: `POST`
  * Parameter: `token`
  * Attack: ``
  * Evidence: `token`
  * Other Info: `The URL contains potentially sensitive information. The following string was found via the pattern: token
token`


Instances: 3

### Solution

Do not pass sensitive information in URIs.

### Reference



#### CWE Id: [ 598 ](https://cwe.mitre.org/data/definitions/598.html)


#### WASC Id: 13

#### Source ID: 3

### [ Information Disclosure - Suspicious Comments ](https://www.zaproxy.org/docs/alerts/10027/)



##### Informational (Medium)

### Description

The response appears to contain suspicious comments which may help an attacker.

* URL: http://localhost:5181/@vite/client
  * Node Name: `http://localhost:5181/@vite/client`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` `\0`, a convention from the rollup ecosyste`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
* Plugins that use 'virtual modules' (e.g. for helper functions), prefix the
* module ID with `\0`, a convention from the ro", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@lucide+svelte@1.57.0_svelte@5.57.2_@typescript-eslint+types@8.72.0_/node_modules/@lucide/svelte/dist/Icon.svelte%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@lucide svelte@1.57.0_svelte@5.57.2_@typescript-eslint types@8.72.0_/node_modules/@lucide/svelte/dist/Icon.svelte (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// @TODO: maybe drop the ext`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// @TODO: maybe drop the extra `lucide-icon` class altogether.", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@lucide+svelte@1.57.0_svelte@5.57.2_@typescript-eslint+types@8.72.0_/node_modules/@lucide/svelte/dist/aliases/prefixed.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@lucide svelte@1.57.0_svelte@5.57.2_@typescript-eslint types@8.72.0_/node_modules/@lucide/svelte/dist/aliases/prefixed.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// Bug aliases`
  * Other Info: `The following pattern was used: \bBUG\b and was detected in likely comment: "// Bug aliases", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@lucide+svelte@1.57.0_svelte@5.57.2_@typescript-eslint+types@8.72.0_/node_modules/@lucide/svelte/dist/aliases/prefixed.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@lucide svelte@1.57.0_svelte@5.57.2_@typescript-eslint types@8.72.0_/node_modules/@lucide/svelte/dist/aliases/prefixed.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// User aliases`
  * Other Info: `The following pattern was used: \bUSER\b and was detected in likely comment: "// User aliases", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@lucide+svelte@1.57.0_svelte@5.57.2_@typescript-eslint+types@8.72.0_/node_modules/@lucide/svelte/dist/aliases/suffixed.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@lucide svelte@1.57.0_svelte@5.57.2_@typescript-eslint types@8.72.0_/node_modules/@lucide/svelte/dist/aliases/suffixed.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// Bug aliases`
  * Other Info: `The following pattern was used: \bBUG\b and was detected in likely comment: "// Bug aliases", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@lucide+svelte@1.57.0_svelte@5.57.2_@typescript-eslint+types@8.72.0_/node_modules/@lucide/svelte/dist/aliases/suffixed.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@lucide svelte@1.57.0_svelte@5.57.2_@typescript-eslint types@8.72.0_/node_modules/@lucide/svelte/dist/aliases/suffixed.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// User aliases`
  * Other Info: `The following pattern was used: \bUSER\b and was detected in likely comment: "// User aliases", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@lucide+svelte@1.57.0_svelte@5.57.2_@typescript-eslint+types@8.72.0_/node_modules/@lucide/svelte/dist/utils/buildLucideIconNode.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@lucide svelte@1.57.0_svelte@5.57.2_@typescript-eslint types@8.72.0_/node_modules/@lucide/svelte/dist/utils/buildLucideIconNode.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `svgson-like format) from a Lucide icon objec`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
 * Creates a Lucide icon node (an svgson-like format) from a Lucide icon object.
 *
 * @param icon The icon to build.
 * @pa", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/performance/entries.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/performance/entries.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO: Investigate why th`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// TODO: Investigate why this happens and how to properly mitigate. For now, this is a workaround to prevent transactions being ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/performance/entries.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/performance/entries.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ves the description from.`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// document URL. `url.full` keeps it, and is what Relay derives the description from.", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/performance/resourceTiming.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/performance/resourceTiming.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `rved so that we can later on drop undefined v`
  * Other Info: `The following pattern was used: \bLATER\b and was detected in likely comment: "// falsy values should be preserved so that we can later on drop undefined values and", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/performance/resourceTiming.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/performance/resourceTiming.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `t the relative time from timeOrigin to respo`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// For TTFB we actually want the relative time from timeOrigin to responseStart", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/web-vitals/emitSpan.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/web-vitals/emitSpan.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ation relies on the user agent`
  * Other Info: `The following pattern was used: \bUSER\b and was detected in likely comment: "// Web vital score calculation relies on the user agent", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/web-vitals/emitSpan.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser-utils@11.7.0/node_modules/@sentry/browser-utils/build/esm/web-vitals/emitSpan.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `transition; see the TODO(standalone) above`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// oxlint-disable-next-line typescript/no-deprecated -- intentional during the v1/v2 transition; see the TODO(standalone) above", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// Pages restored from the back/forward ca`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// Pages restored from the back/forward cache were paused while they were cached.", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ral by Relay if the user opted in via dataCo`
  * Other Info: `The following pattern was used: \bUSER\b and was detected in likely comment: "// Only allow IP inferral by Relay if the user opted in via dataCollection", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/integrations/browserapierrors.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/integrations/browserapierrors.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO: This currently onl`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// TODO: This currently only works for the first client this is setup", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/integrations/httpclient.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/integrations/httpclient.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ess request cookies from XHR`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// Can't access request cookies from XHR", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/integrations/httpcontext.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/integrations/httpcontext.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` "Filter out events from legacy browsers and`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// This attribute is used by the "Filter out events from legacy browsers and crawlers" features on the Sentry backend.", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/integrations/linkederrors.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/integrations/linkederrors.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// This differs from the LinkedErrors in`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// This differs from the LinkedErrors integration in core by using a different exceptionFromError function", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/profiling/UIProfiler.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/profiling/UIProfiler.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ofiling information from scope and resets ru`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
   * Resets profiling information from scope and resets running state (used on failure)
   */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/tracing/browserTracingIntegration.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/tracing/browserTracingIntegration.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO(routing): resolve t`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// TODO(routing): resolve the parameterized route via the route provider (#23551) and set", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/tracing/browserTracingIntegration.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/tracing/browserTracingIntegration.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// the source from it. No router event`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "// the source from it. No router event fires on a restore, so in a framework app this is", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/tracing/request.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/tracing/request.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `s will be generated from the scope and the s`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// which means that the headers will be generated from the scope and the sampling decision is deferred", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/transports/fetch.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry browser@11.7.0/node_modules/@sentry/browser/build/npm/esm/dev/transports/fetch.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ts right before the user is switching pages `
  * Other Info: `The following pattern was used: \bUSER\b and was detected in likely comment: "// frequently sending events right before the user is switching pages (eg. when finishing navigation transactions).", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/asyncContext/stackStrategy.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/asyncContext/stackStrategy.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `**
   * Pop a scope from the stack.
   */`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
   * Pop a scope from the stack.
   */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `Exception` exported from every SDK, this met`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 3 times, the first in likely comment: "/**
   * Captures an exception event and sends it to Sentry.
   *
   * Unlike `captureException` exported from every SDK, this m", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `xt (extra, tags and user) from the scope.
  `
  * Other Info: `The following pattern was used: \bUSER\b and was detected 2 times, the first in likely comment: "/**
   * Adds common information to events.
   *
   * The information includes release and environment from `options`,
   * brea", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/fetch.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/fetch.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `s will be generated from the scope and the s`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// which means that the headers will be generated from the scope and the sampling decision is deferred", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/integrations/consola.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/integrations/consola.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// Debug logs`
  * Other Info: `The following pattern was used: \bDEBUG\b and was detected in likely comment: "// Debug logs", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/integrations/consola.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/integrations/consola.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// Object content from first arg is added `
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// Object content from first arg is added as attributes", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/integrations/eventFilters.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/integrations/eventFilters.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// Error from Google Search App h`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 4 times, the first in likely comment: "// Error from Google Search App https://issuetracker.google.com/issues/396043331", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/integrations/supabase.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/integrations/supabase.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `-conventions/names/#db-queries`
  * Other Info: `The following pattern was used: \bDB\b and was detected in likely comment: "// see: https://getsentry.github.io/sentry-conventions/names/#db-queries", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/integrations/supabase.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/integrations/supabase.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `rpret this as a "db.query.summary"-esque span`
  * Other Info: `The following pattern was used: \bQUERY\b and was detected in likely comment: "// So I think we can interpret this as a "db.query.summary"-esque span name.", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/scope.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/scope.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `   * Clone all data from this scope into a n`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 7 times, the first in likely comment: "/**
   * Clone all data from this scope into a new scope.
   */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/scope.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/scope.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `/**
   * Set the user for this scope.
   `
  * Other Info: `The following pattern was used: \bUSER\b and was detected 2 times, the first in likely comment: "/**
   * Set the user for this scope.
   * Set to `null` to unset the user.
   */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/tracing/dynamicSamplingContext.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/tracing/dynamicSamplingContext.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ally get the scopes from a root span (we use`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// On all other platforms we can actually get the scopes from a root span (we use this as a fallback)", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/tracing/sentrySpan.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/tracing/sentrySpan.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `for browser tracing where we want to adjust t`
  * Other Info: `The following pattern was used: \bWHERE\b and was detected in likely comment: "/**
   * This should generally not be used,
   * but we need it for browser tracing where we want to adjust the start time after", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/tracing/trace.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/tracing/trace.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO(standalone): remove`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// TODO(standalone): remove once the static (transaction) trace lifecycle is dropped.", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/types/spanStatus.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/types/spanStatus.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `d (typically by the user). */`
  * Other Info: `The following pattern was used: \bUSER\b and was detected in likely comment: "/** The operation was cancelled (typically by the user). */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+core@11.7.0/node_modules/@sentry/core/build/esm/utils/request.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry core@11.7.0/node_modules/@sentry/core/build/esm/utils/request.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO: Can we extract bod`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// TODO: Can we extract body data from the request?", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+replay-canvas@11.7.0/node_modules/@sentry/replay-canvas/build/npm/esm/index.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry replay-canvas@11.7.0/node_modules/@sentry/replay-canvas/build/npm/esm/index.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// removes the node from idNodeMap`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "// removes the node from idNodeMap", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+replay@11.7.0/node_modules/@sentry/replay/build/npm/esm/index.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry replay@11.7.0/node_modules/@sentry/replay/build/npm/esm/index.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO: Currently we only `
  * Other Info: `The following pattern was used: \bTODO\b and was detected 6 times, the first in likely comment: "// TODO: Currently we only try to get dynamic stylesheet when it is an empty style element", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+replay@11.7.0/node_modules/@sentry/replay/build/npm/esm/index.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry replay@11.7.0/node_modules/@sentry/replay/build/npm/esm/index.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// removes the node from idNodeMap`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 10 times, the first in likely comment: "// removes the node from idNodeMap", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+replay@11.7.0/node_modules/@sentry/replay/build/npm/esm/index.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry replay@11.7.0/node_modules/@sentry/replay/build/npm/esm/index.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `been exceeded (i.e. user has`
  * Other Info: `The following pattern was used: \bUSER\b and was detected 6 times, the first in likely comment: "// check that the idle timeout has not been exceeded (i.e. user has", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+replay@11.7.0/node_modules/@sentry/replay/build/npm/esm/index.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry replay@11.7.0/node_modules/@sentry/replay/build/npm/esm/index.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `electedIndex to set select value`
  * Other Info: `The following pattern was used: \bSELECT\b and was detected in likely comment: "// Some UI library use selectedIndex to set select value", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+svelte@11.7.0_svelte@5.57.2_@typescript-eslint+types@8.72.0_/node_modules/@sentry/svelte/build/esm/preprocessors.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry svelte@11.7.0_svelte@5.57.2_@typescript-eslint types@8.72.0_/node_modules/@sentry/svelte/build/esm/preprocessors.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// code later on, when the `scrip`
  * Other Info: `The following pattern was used: \bLATER\b and was detected in likely comment: "// code later on, when the `script` hook is executed.", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sentry+sveltekit@11.7.0_@babel+core@7.29.7_supports-color@10.2.2__@sveltejs+kit@3.0.1__5dba4631e593b8bfb88bdb23580dc523/node_modules/@sentry/sveltekit/build/esm/client/load.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sentry sveltekit@11.7.0_@babel core@7.29.7_supports-color@10.2.2__@sveltejs kit@3.0.1__5dba4631e593b8bfb88bdb23580dc523/node_modules/@sentry/sveltekit/build/esm/client/load.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ers the description from `code.function.name`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// Relay infers the description from `code.function.name`, which would drop the route.", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/exports/internal/shared.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/exports/internal/shared.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` StandardSchemaV1 } from '@standard-schema/s`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "/** @import { StandardSchemaV1 } from '@standard-schema/spec' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/exports/internal/shared.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/exports/internal/shared.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ready in its final, user-facing form — eithe`
  * Other Info: `The following pattern was used: \bUSER\b and was detected in likely comment: "/**
 * An `HttpError` whose body is already in its final, user-facing form — either produced by the
 * `handleError` hook on the", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/client-errors.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/client-errors.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `lled multiple times from the same call site.`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "/**
 * `snapshot()` was called multiple times from the same call site. Pass a unique `id` to distinguish the instances.
 * @para", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/client-errors.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/client-errors.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `rrides for the same query are not allowed in `
  * Other Info: `The following pattern was used: \bQUERY\b and was detected 3 times, the first in likely comment: "/**
 * Multiple overrides for the same query are not allowed in a single `updates()` invocation
 * @param {void} _values
 * @ret", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/client-warnings.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/client-warnings.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `entWarningOptions } from './internal/shared.`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 4 times, the first in likely comment: "/** @import { ClientWarningOptions } from './internal/shared.js' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/internal/server.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/internal/server.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` `handleError` or a later `console.error`) ra`
  * Other Info: `The following pattern was used: \bLATER\b and was detected in likely comment: "/**
 * Returns the error thrown by `fn`, for the few places that pass an error on (for example to
 * `handleError` or a later `c", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/internal/server.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/internal/server.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `r, which is omitted from the stack along wit`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
 * Throws the full diagnostic. Unlike shared errors, server-only errors keep their full text in production
 * @param {string", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/internal/shared.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/internal/shared.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `nd the message text from production browser `
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
 * Throws the full diagnostic. Generated helpers throw their URL-only production error inline, so
 * bundlers can remove bot", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/server-errors.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/server-errors.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `(`%name%`) inside a query or prerender functi`
  * Other Info: `The following pattern was used: \bQUERY\b and was detected 7 times, the first in likely comment: "/**
 * Cannot call a command (`%name%`) inside a query or prerender function
 * @param {{ "name": string }} _values
 * @param {S", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/server-errors.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/messages/server-errors.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `erverThrowOptions } from './internal/server.`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 13 times, the first in likely comment: "/** @import { ServerThrowOptions } from './internal/server.js' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/forms/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/forms/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `rowser: navigate to where the submission land`
  * Other Info: `The following pattern was used: \bWHERE\b and was detected in likely comment: "// emulate the browser: navigate to where the submission lands, rendering that", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/forms/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/forms/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `t, SubmitFunction } from './types.js' */`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 4 times, the first in likely comment: "/** @import { ActionResult, SubmitFunction } from './types.js' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/forms/shared.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/forms/shared.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `rt { ActionResult } from './types.js' */`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "/** @import { ActionResult } from './types.js' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/internal/transport.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/internal/transport.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `mport { Transport } from '@sveltejs/kit/hook`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/** @import { Transport } from '@sveltejs/kit/hooks' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/paths/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/paths/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO 4.0 remove this`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// TODO 4.0 remove this", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/paths/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/paths/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `name, RouteParams } from '$app/types' */`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 5 times, the first in likely comment: "/** @import { AssetPath, RouteId, RouteIdWithSearchOrHash, PathnameWithSearchOrHash, ResolvedPathname, RouteParams } from '$app/", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/paths/internal/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/paths/internal/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO get rid of this mod`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// TODO get rid of this module — merge the contents into `../client.js`, and expose it to the", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/paths/internal/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/paths/internal/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `@import { RouteId } from '$app/types' */`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/** @import { RouteId } from '$app/types' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/state/client.svelte.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/state/client.svelte.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` * 	import { page } from '$app/state';
 * </`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "/**
 * A read-only reactive object with information about the current page, serving several use cases:
 * - retrieving the combi", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/state/client.svelte.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/state/client.svelte.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// @ts-expect-error TODO not entirely sure w`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// @ts-expect-error TODO not entirely sure what's going on here", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/state/client.svelte.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/app/state/client.svelte.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `nt skew protection, where `x-sveltekit-versio`
  * Other Info: `The following pattern was used: \bWHERE\b and was detected in likely comment: "/**
 * Mark `updated.current` as `true` if the given version differs from the one
 * the app was hydrated with. Called from the ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `, NavigationEvent } from '@sveltejs/kit' */`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 27 times, the first in likely comment: "/** @import { LoadEvent, NavigationEvent } from '@sveltejs/kit' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `/** @import { Query } from './remote-fu`
  * Other Info: `The following pattern was used: \bQUERY\b and was detected 8 times, the first in likely comment: "/** @import { Query } from './remote-functions/query/instance.svelte.js' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// abort if user navigated during up`
  * Other Info: `The following pattern was used: \bUSER\b and was detected 8 times, the first in likely comment: "// abort if user navigated during update", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `Superseeded by both later invalidate(All)s an`
  * Other Info: `The following pattern was used: \bLATER\b and was detected 4 times, the first in likely comment: "/**
 * @type {{}}
 * The latest invalidate(All) token. Superseeded by both later invalidate(All)s and navigations.
 * This is se", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `[]>}
 * @deprecated TODO 4.0 get rid of this`
  * Other Info: `The following pattern was used: \bTODO\b and was detected 11 times, the first in likely comment: "/**
 * navigation index -> any
 * @type {Record<string, any[]>}
 * @deprecated TODO 4.0 get rid of this
 */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `en-parse to prevent bugs`
  * Other Info: `The following pattern was used: \bBUGS\b and was detected in likely comment: "// as above, serialize-then-parse to prevent bugs", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/client.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `warn` and the place where `warn` was called`
  * Other Info: `The following pattern was used: \bWHERE\b and was detected 7 times, the first in likely comment: "// skip over `warn` and the place where `warn` was called", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/fetcher.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/fetcher.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// where at some point clien`
  * Other Info: `The following pattern was used: \bWHERE\b and was detected in likely comment: "// where at some point client.js will show up, leading to false positives.", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/fetcher.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/fetcher.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ly if it was called from `load`.`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 3 times, the first in likely comment: "// same time, but not necessarily if it was called from `load`.", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/focus.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/focus.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `hromium and a frame later elsewhere`
  * Other Info: `The following pattern was used: \bLATER\b and was detected in likely comment: "// removing `tabindex` blurs it again, synchronously in Chromium and a frame later elsewhere", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/focus.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/focus.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `mmediately cycle up from the end of the page`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "// shift-tabbing won't immediately cycle up from the end of the page on Chromium", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/ndjson.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/ndjson.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `parsed JSON objects from a ReadableStream of`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
 * Yields parsed JSON objects from a ReadableStream of newline-delimited JSON.
 * Each yielded value is the raw `JSON.parse`", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/payload.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/payload.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` {SvelteKitPayload} from 'types'; */`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/** @import {SvelteKitPayload} from 'types'; */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/session-storage.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/session-storage.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `/**
 * Read a value from `sessionStorage`
 *`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
 * Read a value from `sessionStorage`
 * @param {string} key
 * @param {(value: string) => any} parse
 */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/snapshots.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/snapshots.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `-mounting, and Vite query strings (stripped h`
  * Other Info: `The following pattern was used: \bQUERY\b and was detected in likely comment: "// re-mounting, and Vite query strings (stripped here) change on module invalidation", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/snapshots.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/snapshots.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `runs on navigations where there is no capture`
  * Other Info: `The following pattern was used: \bWHERE\b and was detected in likely comment: "/**
 * A lifecycle function that captures state before navigating and restores it when traversing history.
 *
 * By default, the", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/stream.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/stream.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `/**
 * Reads from a stream, decoding `
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
 * Reads from a stream, decoding it as text and yielding each block of content
 * separated by `delimiter`. The trailing blo", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/utils.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/client/utils.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO replace the try/cat`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// TODO replace the try/catch with `URL.parse` when browser support allows (Chrome 126, Firefox 126, Safari 18)", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/error-chain.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/error-chain.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `mport { Component } from 'svelte'; */`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "/** @import { Component } from 'svelte'; */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/pathname.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/pathname.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `xtract the route ID from a decoded, base-str`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
 * Extract the route ID from a decoded, base-stripped, suffix-stripped pathname,
 * e.g. `/_app/routes/blog/[slug]` -> `/blo", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/shared.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/shared.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO replace with `bytes`
  * Other Info: `The following pattern was used: \bTODO\b and was detected 2 times, the first in likely comment: "// TODO replace with `bytes.toBase64({ alphabet: 'base64url', omitPadding: true })` when we require Node >= 25", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/shared.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/shared.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `pages can be served from any origin
 * @para`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "/**
 * Same-origin urls are keyed by path, so prerendered pages can be served from any origin
 * @param {URL} url
 * @param {{ o", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/utils.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/utils.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `
 * `ReadableStream.from`, for runtimes that`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
 * `ReadableStream.from`, for runtimes that don't support it (as of writing, every Bun release)
 * @template T
 * @param {As", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/utils.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/runtime/utils.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO remove the casts on`
  * Other Info: `The following pattern was used: \bTODO\b and was detected 3 times, the first in likely comment: "// TODO remove the casts once TypeScript's lib includes `ReadableStream.from`", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/telemetry.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/telemetry.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `Span, SpanContext } from '@opentelemetry/api`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/** @import { Span, SpanContext } from '@opentelemetry/api' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/utils/regex.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/utils/regex.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO replace with `RegEx`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// TODO replace with `RegExp.escape(str)` when we require Node >= 24", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/utils/routing.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/utils/routing.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `tcher, ParamValue } from '@sveltejs/kit/para`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/** @import { ParamMatcher, ParamValue } from '@sveltejs/kit/params' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/utils/url.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/utils/url.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` Relative reference from `from` to `to`, whi`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 3 times, the first in likely comment: "/**
 * Relative reference from `from` to `to`, which must differ only by a trailing slash
 * @param {string} from
 * @param {str", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/@sveltejs+kit@3.0.1_@opentelemetry+api@1.9.1_@sveltejs+vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/utils/url.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/@sveltejs kit@3.0.1_@opentelemetry api@1.9.1_@sveltejs vite-plugin-svelte@7.3.1_svelte@_4100c4c88536c3798fe2fdf0393a5d27/node_modules/@sveltejs/kit/src/utils/url.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO replace the try/cat`
  * Other Info: `The following pattern was used: \bTODO\b and was detected in likely comment: "// TODO replace the try/catch with `URL.parse` when browser support allows (Chrome 126, Firefox 126, Safari 18)", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/magic-string@0.30.21/node_modules/magic-string/dist/magic-string.es.mjs%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/magic-string@0.30.21/node_modules/magic-string/dist/magic-string.es.mjs (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `. via empty chunks, where start === end)`
  * Other Info: `The following pattern was used: \bWHERE\b and was detected in likely comment: "// Prevent infinite loop (e.g. via empty chunks, where start === end)", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.pnpm/magic-string@0.30.21/node_modules/magic-string/dist/magic-string.es.mjs%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.pnpm/magic-string@0.30.21/node_modules/magic-string/dist/magic-string.es.mjs (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// TODO is this block neces`
  * Other Info: `The following pattern was used: \bTODO\b and was detected 4 times, the first in likely comment: "// TODO is this block necessary?...", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/create-subscriber-AI66YQnh.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/create-subscriber-AI66YQnh.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ss MediaQuery {
* 	#query;
* 	#subscribe;
*
*`
  * Other Info: `The following pattern was used: \bQUERY\b and was detected in likely comment: "/**
* Returns a `subscribe` function that integrates external event-based systems with Svelte's reactivity.
* It's particularly ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/devalue-DaXSCSsk.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/devalue-DaXSCSsk.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `eys
* in hand, e.g. from a foreign runtime —`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 3 times, the first in likely comment: "/**
* Given the own enumerable string keys of an array-like value, in property
* order, returns the leading run of them that are", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/events-BJzkEDn6.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/events-BJzkEDn6.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `, as it means the
* user probably called the`
  * Other Info: `The following pattern was used: \bUSER\b and was detected in likely comment: "/**
* In dev, warn if an event handler is not a function, as it means the
* user probably called the handler or forgot to add a ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/index-client-COOEPr3i.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/index-client-COOEPr3i.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `a Safari <18 bug
	* TODO 6.0 remove this, if`
  * Other Info: `The following pattern was used: \bTODO\b and was detected 3 times, the first in likely comment: "/**
	* The default overflow style, stashed so we can revert changes during the transition
	* that are necessary to work around a", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/index-client-COOEPr3i.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/index-client-COOEPr3i.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `he current effect — later, inside `pause_effe`
  * Other Info: `The following pattern was used: \bLATER\b and was detected in likely comment: "/**
* Called inside block effects as `$.transition(...)`. This creates a transition manager and
* attaches it to the current eff", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/index-client-COOEPr3i.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/index-client-COOEPr3i.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ion, ActionReturn } from '../action/public' `
  * Other Info: `The following pattern was used: \bFROM\b and was detected 36 times, the first in likely comment: "/** @import { Action, ActionReturn } from '../action/public' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/index-client-COOEPr3i.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/index-client-COOEPr3i.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `m/elements/bindings/select.js`
  * Other Info: `The following pattern was used: \bSELECT\b and was detected 8 times, the first in likely comment: "//#region node_modules/.pnpm/svelte@5.57.2_@typescript-eslint+types@8.72.0/node_modules/svelte/src/internal/client/dom/elements/", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/index-client-COOEPr3i.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/index-client-COOEPr3i.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ydration to avoid a bug when someone resets`
  * Other Info: `The following pattern was used: \bBUG\b and was detected in likely comment: "/**
* The value/checked attribute in the template actually corresponds to the defaultValue property, so we need
* to remove it u", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/legacy-client-OsvNNMpM.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/legacy-client-OsvNNMpM.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `des, TemplateNode } from '#client' */`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 11 times, the first in likely comment: "/** @import { Effect, EffectNodes, TemplateNode } from '#client' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `/**
* TODO replace with Promis`
  * Other Info: `The following pattern was used: \bTODO\b and was detected 3 times, the first in likely comment: "/**
* TODO replace with Promise.withResolvers once supported widely enough
* @template [T=void]
*/", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ``, and `c` derive
* from, in case it's an it`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 30 times, the first in likely comment: "/**
* When encountering a situation like `let [a, b, c] = $derived(blah())`,
* we need to stash an intermediate value that `a`, ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `e flawed. This is a bug in Svelte, not your`
  * Other Info: `The following pattern was used: \bBUG\b and was detected 2 times, the first in likely comment: "/**
* An invariant violation occurred, meaning Svelte's internal assumptions were flawed. This is a bug in Svelte, not your app ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `shaken out
* if the user doesn't use the `hy`
  * Other Info: `The following pattern was used: \bUSER\b and was detected 2 times, the first in likely comment: "/**
* Use this variable to guard everything related to hydration code so it can be treeshaken out
* if the user doesn't use the ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `tashing
	* them for later execution as approp`
  * Other Info: `The following pattern was used: \bLATER\b and was detected 3 times, the first in likely comment: "/**
	* Traverse the effect tree, executing effects or stashing
	* them for later execution as appropriate
	* @param {Effect} roo", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/runtime-77Em84YD.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `tive) dependencies (where always creating a S`
  * Other Info: `The following pattern was used: \bWHERE\b and was detected 2 times, the first in likely comment: "/**
* A set of signals we have already seen while traversing in mark_reactions.
* Not always set to balance the common case of s", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/shared-D9FG1Rmb.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/shared-D9FG1Rmb.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `import { Readable } from './public' */`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 5 times, the first in likely comment: "/** @import { Readable } from './public' */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/tailwind-merge.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/tailwind-merge.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `/**
			* User Select
			* @see ht`
  * Other Info: `The following pattern was used: \bUSER\b and was detected in likely comment: "/**
			* User Select
			* @see https://tailwindcss.com/docs/user-select
			*/", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/tailwind-merge.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/tailwind-merge.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `m baseConfig Config where other config will b`
  * Other Info: `The following pattern was used: \bWHERE\b and was detected in likely comment: "/**
* @param baseConfig Config where other config will be merged into. This object will be mutated.
* @param configExtension Par", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/tailwind-merge.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/tailwind-merge.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `t-bottom-left
			* @todo class group will be`
  * Other Info: `The following pattern was used: \bTODO\b and was detected 2 times, the first in likely comment: "/**
			* Inset Inline Start
			* @see https://tailwindcss.com/docs/top-right-bottom-left
			* @todo class group will be renamed ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/tailwind-merge.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/tailwind-merge.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `this file is copied from https://github.com/`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 3 times, the first in likely comment: "/**
* The code in this file is copied from https://github.com/lukeed/clsx and modified to suit the needs of tailwind-merge bette", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/tailwind-variants.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/tailwind-variants.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `/**
			* User Select
			* @see ht`
  * Other Info: `The following pattern was used: \bUSER\b and was detected in likely comment: "/**
			* User Select
			* @see https://tailwindcss.com/docs/user-select
			*/", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/tailwind-variants.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/tailwind-variants.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `radient Color Stops From Position
			* @see `
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "/**
			* Gradient Color Stops From Position
			* @see https://tailwindcss.com/docs/gradient-color-stops
			*/", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/tailwind-variants.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/tailwind-variants.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `t-bottom-left
			* @todo class group will be`
  * Other Info: `The following pattern was used: \bTODO\b and was detected 2 times, the first in likely comment: "/**
			* Inset Inline Start
			* @see https://tailwindcss.com/docs/top-right-bottom-left
			* @todo class group will be renamed ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/node_modules/.vite/deps/warnings-CYrwIoaM.js%3Fv=07d62b93
  * Node Name: `http://localhost:5181/node_modules/.vite/deps/warnings-CYrwIoaM.js (v)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ue` property of a `<select multiple>` element `
  * Other Info: `The following pattern was used: \bSELECT\b and was detected in likely comment: "/**
* The `value` property of a `<select multiple>` element should be an array, but it received a non-array value. The selection", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/admin.ts
  * Node Name: `http://localhost:5181/src/lib/admin.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `.is_org_admin` (the ADMIN role,
* or a Django`
  * Other Info: `The following pattern was used: \bADMIN\b and was detected in likely comment: "/**
* Whether the signed-in user administers the current org.
*
* The one place the web app decides this. It reads `is_organizat", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/components/ErrorPage.svelte
  * Node Name: `http://localhost:5181/src/lib/components/ErrorPage.svelte`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `/** Error message from the server (optiona`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/** Error message from the server (optional) */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/utils/paths.ts
  * Node Name: `http://localhost:5181/src/lib/utils/paths.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` form
* `resolve()` from `$app/paths` takes `
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
* Mark a dynamically assembled string as an internal pathname, in the form
* `resolve()` from `$app/paths` takes one.
*
* Sv", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/billing.ts
  * Node Name: `http://localhost:5181/src/lib/v2/billing.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `/**
* Where an admin goes to lift a plan`
  * Other Info: `The following pattern was used: \bADMIN\b and was detected 2 times, the first in likely comment: "/**
* Where an admin goes to lift a plan limit, or null for a member and on an
* install without billing, where a refusal shows ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/billing.ts
  * Node Name: `http://localhost:5181/src/lib/v2/billing.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `y check here starts from it.
*/`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "/**
* Billing on screen, browser-safe. `data.billing` is the shell's probe of
* `GET /api/billing/` (`#lib/server/v2/billing.js`", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/components/CommandPalette.svelte
  * Node Name: `http://localhost:5181/src/lib/v2/components/CommandPalette.svelte`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ce.
	 *
	 * Empty query shows actions rathe`
  * Other Info: `The following pattern was used: \bQUERY\b and was detected 2 times, the first in likely comment: "/**
	 * One search across every record type, opened with ⌘K.
	 *
	 * v1 had a search box per list, each scoped to that list, ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/components/DuplicateNotice.svelte
  * Node Name: `http://localhost:5181/src/lib/v2/components/DuplicateNotice.svelte`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` cannot overwrite a later one (the portal's a`
  * Other Info: `The following pattern was used: \bLATER\b and was detected in likely comment: "/**
	 * "Possible duplicates" beside a create form, while it is being typed.
	 *
	 * Debounced so a normal typing speed asks ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/components/DuplicateNotice.svelte
  * Node Name: `http://localhost:5181/src/lib/v2/components/DuplicateNotice.svelte`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// A body, not a query string: what is bei`
  * Other Info: `The following pattern was used: \bQUERY\b and was detected in likely comment: "// A body, not a query string: what is being typed is an email address", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/components/Sidebar.svelte
  * Node Name: `http://localhost:5181/src/lib/v2/components/Sidebar.svelte`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` the server-derived admin fact (`isOrgAdmin` `
  * Other Info: `The following pattern was used: \bADMIN\b and was detected 2 times, the first in likely comment: "/**
	 * One flat tree, grouped by what the person is doing rather than by which
	 * Django app owns the model. Every label mat", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/custom-objects.ts
  * Node Name: `http://localhost:5181/src/lib/v2/custom-objects.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `s the org may have, from the `/objects/` ans`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
* The most objects the org may have, from the `/objects/` answer's `limit`.
* An older or community API sends none, so today", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/enums.ts
  * Node Name: `http://localhost:5181/src/lib/v2/enums.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` labels are derived where they differ.
*
* CA`
  * Other Info: `The following pattern was used: \bWHERE\b and was detected in likely comment: "/**
* Option lists for the list-page filters. Values are what goes on the wire;
* labels are derived where they differ.
*
* CASE", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/enums.ts
  * Node Name: `http://localhost:5181/src/lib/v2/enums.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `etail page's status select.
*/`
  * Other Info: `The following pattern was used: \bSELECT\b and was detected 2 times, the first in likely comment: "/**
* The statuses the leads LIST can display. `LeadListView` excludes `converted`
* outright and splits `closed` into a `close_", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/enums.ts
  * Node Name: `http://localhost:5181/src/lib/v2/enums.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ges read the stages from the API. What a sta`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 4 times, the first in likely comment: "/**
* Deal stages are configured per org and per pipeline (`DealStage`), so there
* is no stage list here: pages read the stages", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/enums.ts
  * Node Name: `http://localhost:5181/src/lib/v2/enums.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `t is the whole set. ADMIN and USER.
* Role is`
  * Other Info: `The following pattern was used: \bADMIN\b and was detected in likely comment: "/**
* common.Profile.role. Two values, and that is the whole set. ADMIN and USER.
* Role is server-derived from the profile; not", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/format.ts
  * Node Name: `http://localhost:5181/src/lib/v2/format.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `es a page
* derives from rows it holds; tota`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "/**
* Rows that each carry a currency, added up per currency in the shape
* `moneyEach` prints: ordered by code, zeros dropped. ", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/interactions.ts
  * Node Name: `http://localhost:5181/src/lib/v2/interactions.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `/** Seconds from `iso` to `now`, or `
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/** Seconds from `iso` to `now`, or null when `iso` is not a date. */", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/lead-sources.ts
  * Node Name: `http://localhost:5181/src/lib/v2/lead-sources.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `* A record's source select: the active sources`
  * Other Info: `The following pattern was used: \bSELECT\b and was detected in likely comment: "/**
* A record's source select: the active sources in order, plus the record's
* current value when it is retired or unknown, so", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/lead-sources.ts
  * Node Name: `http://localhost:5181/src/lib/v2/lead-sources.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `t. The list comes
* from `GET /api/leads/sou`
  * Other Info: `The following pattern was used: \bFROM\b and was detected in likely comment: "/**
* The org's lead sources as pickers, filters and labels read them.
*
* Browser-safe, so `.svelte` files and tests can import", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/pickers.ts
  * Node Name: `http://localhost:5181/src/lib/v2/pickers.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` into `null`. So an admin who opens an edit f`
  * Other Info: `The following pattern was used: \bADMIN\b and was detected 2 times, the first in likely comment: "/**
* Keeping a stored target that the picker list cannot offer.
*
* Every people picker on the settings pages is built from
* `", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/lib/v2/pickers.ts
  * Node Name: `http://localhost:5181/src/lib/v2/pickers.ts`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: ` keeps what it has. Where
* the server re-add`
  * Other Info: `The following pattern was used: \bWHERE\b and was detected in likely comment: "/**
* Whether two id lists hold the same ids, ignoring order and repeats.
*
* For forms whose many-to-many picker cannot show ev", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/routes/(app&29/+page.svelte
  * Node Name: `http://localhost:5181/src/routes/(app)/ page.svelte`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `which was generated from a count`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "// It used to close with "Those are first", which was generated from a count", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/routes/(app&29/leads/%255Bid%255D/edit/+page.svelte
  * Node Name: `http://localhost:5181/src/routes/(app)/leads/[id]/edit/ page.svelte`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `ction of the status select, and this form mirr`
  * Other Info: `The following pattern was used: \bSELECT\b and was detected in likely comment: "/**
	 * Editing a lead.
	 *
	 * The create form's job is to ask for as little as possible. An edit form's
	 * job is differe", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/routes/(app&29/leads/new/+page.svelte
  * Node Name: `http://localhost:5181/src/routes/(app)/leads/new/ page.svelte`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `// Seeded from the load once, on p`
  * Other Info: `The following pattern was used: \bFROM\b and was detected 2 times, the first in likely comment: "// Seeded from the load once, on purpose: a half-typed form must not be", see evidence field for the suspicious comment/snippet.`
* URL: http://localhost:5181/src/routes/(app&29/leads/new/+page.svelte
  * Node Name: `http://localhost:5181/src/routes/(app)/leads/new/ page.svelte`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `n the list a moment later.`
  * Other Info: `The following pattern was used: \bLATER\b and was detected in likely comment: "// and be unfindable in the list a moment later.", see evidence field for the suspicious comment/snippet.`


Instances: 147

### Solution

Remove all comments that return information that may help an attacker and fix any underlying problems they refer to.

### Reference



#### CWE Id: [ 615 ](https://cwe.mitre.org/data/definitions/615.html)


#### WASC Id: 13

#### Source ID: 3

### [ Session Management Response Identified ](https://www.zaproxy.org/docs/alerts/10112/)



##### Informational (Medium)

### Description

The given response has been identified as containing a session management token. The 'Other Info' field contains a set of header tokens that can be used in the Header Based Session Management Method. If the request is in a context which has a Session Management Method set to "Auto-Detect" then this rule will change the session management to use the tokens identified.

* URL: http://localhost:5181/login
  * Node Name: `http://localhost:5181/login`
  * Method: `GET`
  * Parameter: `oauth_code_verifier`
  * Attack: ``
  * Evidence: `oauth_code_verifier`
  * Other Info: `cookie:oauth_code_verifier
cookie:oauth_state`
* URL: http://localhost:5181/login
  * Node Name: `http://localhost:5181/login ()(email)`
  * Method: `POST`
  * Parameter: `oauth_code_verifier`
  * Attack: ``
  * Evidence: `oauth_code_verifier`
  * Other Info: `cookie:oauth_code_verifier
cookie:oauth_state`
* URL: http://localhost:5181/login/verify%3Ftoken=d5bf89b4ee1193066418424b252036a277845aa379070e05130b080277f0a99c
  * Node Name: `http://localhost:5181/login/verify (token)`
  * Method: `POST`
  * Parameter: `jwt_access`
  * Attack: ``
  * Evidence: `jwt_access`
  * Other Info: `cookie:jwt_access
cookie:jwt_refresh`
* URL: http://localhost:5181/org%3F/selectOrg
  * Node Name: `http://localhost:5181/org (/selectOrg)(org_id,org_name)`
  * Method: `POST`
  * Parameter: `jwt_access`
  * Attack: ``
  * Evidence: `jwt_access`
  * Other Info: `cookie:jwt_access
cookie:jwt_refresh
cookie:org`


Instances: 4

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/)



#### Source ID: 3

### [ User Controllable HTML Element Attribute (Potential XSS) ](https://www.zaproxy.org/docs/alerts/10031/)



##### Informational (Low)

### Description

This check looks at user-supplied input in query string parameters and POST data to identify where certain HTML attribute values might be controlled. This provides hot-spot detection for XSS (cross-site scripting) that will require further review by a security analyst to determine exploitability.

* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit%3F/save
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit (/save)(assigned_to,assigned_to_original,cf__rendered,company_name,description,email,first_name,industry,job_title,last_name,opportunity_amount,phone,source,source_detail,source_ref,status,website)`
  * Method: `POST`
  * Parameter: `assigned_to`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit?/save

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
assigned_to=0f9bea8b-ae24-4c8e-8c4a-bd497cf524bb

The user-controlled value was:
0f9bea8b-ae24-4c8e-8c4a-bd497cf524bb`
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit%3F/save
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit (/save)(assigned_to,assigned_to_original,cf__rendered,company_name,description,email,first_name,industry,job_title,last_name,opportunity_amount,phone,source,source_detail,source_ref,status,website)`
  * Method: `POST`
  * Parameter: `assigned_to_original`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit?/save

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
assigned_to_original=0f9bea8b-ae24-4c8e-8c4a-bd497cf524bb

The user-controlled value was:
0f9bea8b-ae24-4c8e-8c4a-bd497cf524bb`
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit%3F/save
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit (/save)(assigned_to,assigned_to_original,cf__rendered,company_name,description,email,first_name,industry,job_title,last_name,opportunity_amount,phone,source,source_detail,source_ref,status,website)`
  * Method: `POST`
  * Parameter: `company_name`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit?/save

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
company_name=Sec User Co mwv4fksu

The user-controlled value was:
sec user co mwv4fksu`
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit%3F/save
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit (/save)(assigned_to,assigned_to_original,cf__rendered,company_name,description,email,first_name,industry,job_title,last_name,opportunity_amount,phone,source,source_detail,source_ref,status,website)`
  * Method: `POST`
  * Parameter: `email`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit?/save

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
email=sec.2a5df64b-0663-4c30-ad8c-10a9c3cf792a@example.com

The user-controlled value was:
sec.2a5df64b-0663-4c30-ad8c-10a9c3cf792a@example.com`
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit%3F/save
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit (/save)(assigned_to,assigned_to_original,cf__rendered,company_name,description,email,first_name,industry,job_title,last_name,opportunity_amount,phone,source,source_detail,source_ref,status,website)`
  * Method: `POST`
  * Parameter: `first_name`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit?/save

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
first_name=Sec

The user-controlled value was:
sec`
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit%3F/save
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit (/save)(assigned_to,assigned_to_original,cf__rendered,company_name,description,email,first_name,industry,job_title,last_name,opportunity_amount,phone,source,source_detail,source_ref,status,website)`
  * Method: `POST`
  * Parameter: `last_name`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit?/save

appears to include user input in:
a(n) [input] tag [value] attribute

The user input found was:
last_name=UserOwned mwv4fksu

The user-controlled value was:
userowned mwv4fksu`
* URL: http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit%3F/save
  * Node Name: `http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit (/save)(assigned_to,assigned_to_original,cf__rendered,company_name,description,email,first_name,industry,job_title,last_name,opportunity_amount,phone,source,source_detail,source_ref,status,website)`
  * Method: `POST`
  * Parameter: `status`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://localhost:5181/leads/f1ba9d58-9026-48ea-b31a-025088aab213/edit?/save

appears to include user input in:
a(n) [option] tag [value] attribute

The user input found was:
status=in process

The user-controlled value was:
in process`


Instances: 7

### Solution

Validate all input and sanitize output it before writing to any HTML attributes.

### Reference


* [ https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html ](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html)


#### CWE Id: [ 20 ](https://cwe.mitre.org/data/definitions/20.html)


#### WASC Id: 20

#### Source ID: 3


