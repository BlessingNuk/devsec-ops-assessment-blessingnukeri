# Container security (Block 3)

This block containerises the React frontend (`application/country-flags-app-main`) and runs it with a hardened Docker Compose file. The pipeline scans the image for vulnerabilities.

| Deliverable | File |
|---|---|
| Dockerfile | `application/country-flags-app-main/Dockerfile` |
| nginx config | `application/country-flags-app-main/nginx.conf` |
| Compose file | `infrastructure/docker-compose.yml` |
| Image scan | `container-scan` job in `.github/workflows/secure-pipeline.yml` |

The brief shows a single `application/Dockerfile`. The provided source is two separate apps, so the Dockerfile sits inside the app it builds.

## Dockerfile

Two stages:

1. **Build.** `node:22-alpine` runs `npm ci --ignore-scripts` and `npm run build`.
2. **Run.** `nginxinc/nginx-unprivileged` serves the files in `build/`. Node, npm and `node_modules` are not in the final image.

| Decision | Reason |
|---|---|
| Multi-stage build | The final image has only the static files and nginx. The build tools never ship. |
| `nginx-unprivileged` on Alpine | A small base image that already runs as a non-root user (101) on port 8080. |
| Version tag pinned (`1.30.6-alpine3.24`) | The base image does not change between builds unless someone edits the file. |
| `npm ci --ignore-scripts` | Installs the exact versions in `package-lock.json`. Dependency install scripts do not run during the build. |
| `.dockerignore` | Keeps `node_modules`, local builds and `.env*` files out of the build context. |
| `REACT_APP_API_URL` as a build argument | React bakes the API address into the JavaScript at build time. It is a public URL, not a secret. |
| `nginx.conf` | Hides the nginx version (`server_tokens off`), adds `X-Content-Type-Options`, `X-Frame-Options` and `Referrer-Policy` headers, and sends unknown paths to `index.html` so the router works. |

## Compose file

| Setting | Effect |
|---|---|
| `user: "101:101"` | The container never runs as root. |
| `read_only: true` | The container filesystem cannot be changed. |
| `tmpfs: /tmp` | The one writable place, kept in memory. |
| `cap_drop: ALL` | The container has no Linux capabilities. |
| `no-new-privileges` | A process cannot gain more rights than it started with. |
| `mem_limit`, `cpus`, `pids_limit` | 256 MB, half a CPU and 100 processes, so one container cannot starve the host. |
| `127.0.0.1:3000:8080` | The port opens on the local machine only. The backend allows CORS from `http://localhost:3000`, so the frontend uses port 3000. |
| `healthcheck` | Requests the home page every 30 seconds. |

Run it with:

```
docker compose -f infrastructure/docker-compose.yml up --build
```

Then open `http://localhost:3000`. The page loads, but the country list stays empty unless the backend is running on `http://localhost:8081`.

I checked the running container with `docker inspect`: user 101, read-only filesystem, all capabilities dropped, `no-new-privileges`, the memory and process limits, and a `healthy` health check. Writing to the site folder fails with "Read-only file system".

## Image scanning

The `container-scan` job builds the image and runs `trivy image --severity HIGH,CRITICAL`. It saves a JSON report as an artifact and **fails the job if it finds anything**.

### Result of the first scan

The scan found **28 HIGH or CRITICAL vulnerabilities (5 critical, 23 high)**. All of them are in operating-system packages of the nginx base image, not in the application code. The affected packages are `nginx`, `libxml2`, `libexpat`, `libxslt`, `curl`, `libcurl`, `openssl` (`libcrypto3` and `libssl3`), `musl`, `zlib` and `brotli-libs`.

This block does not fix them. The scan did its job: it caught them.

I tested one possible fix in a temporary copy. Adding `apk upgrade` to the final stage brings the count from 28 to 6. The 6 left are all `nginx` and need version 1.30.7, which the Alpine package repository had not published yet. Applying it would need `USER root` for one step.

## Limits

- **Only the frontend is containerised.** The backend has no Dockerfile. I also found that the backend does not build as provided: its `pom.xml` sets `java.version` to 11 but the code uses records (Java 16 or later), and the Checkstyle plugin points at a `checkstyle.xml` that does not exist. It builds with `-Djava.version=17 -Dcheckstyle.skip=true`.
- **The base image is pinned by tag, not by digest.** A tag can be re-pointed. A digest cannot.
- **The scan fails the build on any HIGH or CRITICAL finding.** With the base image as it is, the `container-scan` job is red. Change `--exit-code 1` to `--exit-code 0` to make it report-only.
- **No image signing, no SBOM and no runtime monitoring.**
- **Not yet run on GitHub.** The build, scan and gate were run locally with the same commands.
