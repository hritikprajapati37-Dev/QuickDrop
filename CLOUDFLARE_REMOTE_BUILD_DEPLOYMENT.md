# QuickDrop Remote Container Build and Deployment

## Decision

QuickDrop can deploy its Flask Container without Docker installed on the
developer computer. The repository now includes a GitHub Actions production
workflow at `.github/workflows/cloudflare-container-deploy.yml`. It runs on a
GitHub-hosted Ubuntu runner, where Docker builds the existing `Dockerfile`, and
then runs `npx wrangler deploy` to publish the Worker and Container image.

The preferred alternative is **Cloudflare Workers Builds**, connected directly
to this GitHub repository. Workers Builds can also run `npx wrangler deploy`
and build the Dockerfile in Cloudflare's managed build environment. Configure
only one automatic production deployment system at a time to avoid concurrent
rollouts.

## What does not require Docker locally

- Editing the Worker and Flask source.
- Running non-container syntax/unit tests.
- Pushing code to GitHub.
- Triggering the GitHub Actions workflow or Cloudflare Workers Builds.

Local `wrangler deploy` still requires Docker because it builds a Dockerfile
image on the local machine. Do not run it on this computer.

## Required secure setup

1. Use a Cloudflare account on a **Workers Paid** plan with Containers enabled.
2. In the Cloudflare dashboard, create or select the existing Worker named
   `quickdrop-edge-gateway` and retain the required workers.dev route.
3. Set Worker runtime secrets in the Cloudflare dashboard, not GitHub source:
   - `MONGO_URI`
   - `JWT_SECRET_KEY`
   - optionally `MONGO_DB_NAME`
4. In GitHub, create an environment named `production` and require approval if
   production pushes should be reviewed.
5. Add `CLOUDFLARE_API_TOKEN` to that GitHub environment. The token needs both
   **Workers Editor** (for the existing Worker) and **Containers Edit** (also
   shown as `Workers Containers Write` in API documentation). Containers Edit
   is required because `wrangler deploy` calls the account Containers API after
   Docker builds the image. Do not add database or JWT secrets to GitHub.
6. Confirm the Cloudflare Worker name in the dashboard matches
   `wrangler.jsonc` before enabling automatic deployment.

## GitHub Actions deployment

The workflow is manual (`workflow_dispatch`) and runs automatically on pushes
to `main` that change backend, Container, Worker, or dashboard files.

1. Commit and push the Container migration files and this workflow to `main`.
2. In GitHub, open **Actions > Deploy QuickDrop Cloudflare Container > Run
   workflow**. The remote runner builds the Docker image and deploys it.
3. Wait for the Cloudflare Container provision/rollout to complete. A Worker
   can become reachable before its Container is ready.
4. Run the production checks listed below.

## Cloudflare Workers Builds alternative

1. In the Cloudflare dashboard open **Workers & Pages > quickdrop-edge-gateway
   > Settings > Builds**.
2. Connect `hritikprajapati37-Dev/QuickDrop`, use root directory `.`, and set
   the production branch to `main`.
3. Set deploy command to `npx wrangler deploy`; leave the build command empty.
4. Set any build token required by the dashboard integration. Runtime database
   secrets remain Worker secrets, not build variables.
5. Disable or do not enable the GitHub Actions production workflow to avoid two
   systems deploying the same Worker.

## Production verification commands

Use non-production accounts and do not echo passwords in terminal history:

```powershell
curl.exe -i https://quickdrop.hritikprajapati37.workers.dev/api/health
curl.exe -i -X POST https://quickdrop.hritikprajapati37.workers.dev/api/auth/login -H "Content-Type: application/json" -d '{"phone":"<test-phone>","password":"<test-password>"}'
curl.exe -i -X POST https://quickdrop.hritikprajapati37.workers.dev/api/login -H "Content-Type: application/json" -d '{"email":"<admin-email>","password":"<admin-password>"}'
curl.exe -i https://quickdrop.hritikprajapati37.workers.dev/admin.html
curl.exe -i https://quickdrop.hritikprajapati37.workers.dev/receiver.html
```

Use the returned Admin bearer token only for the protected database probe:

```powershell
curl.exe -i -H "Authorization: Bearer <admin-token>" https://quickdrop.hritikprajapati37.workers.dev/api/internal/db-health
```

Expected success criteria are HTTP 200 from health with `database: connected`,
successful login responses with a token and the correct role, and HTTP 200 for
the static pages. A build success alone is not proof of any of these outcomes.

## Atlas networking

The Container requires outbound TLS connectivity to Atlas. Do not change the
Atlas access list until the actual Container egress requirement is confirmed.
Cloudflare Workers TCP egress does not use the published Cloudflare proxy IP
ranges or provide a normal Worker a stable source IP. If Atlas requires a
strict IP allowlist, obtain and validate a supported stable-egress/private
network design before enabling production traffic.

## Current test status

No remote build or production deployment has been triggered by this change.
Docker remains absent from the local computer by design. The prior local
Container dry-run was blocked only because local Docker is unavailable; the
GitHub/Cloudflare remote build paths remove that local prerequisite.
