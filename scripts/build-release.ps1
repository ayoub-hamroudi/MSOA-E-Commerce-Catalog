param([string]$Tag = "catalog-service:cat01-candidate", [string]$RuntimeBase = "eclipse-temurin:17-jre-jammy@sha256:fd8fcfc0a08450cb9989b780d5c2d4e62d10d94bb7a0624e41d5431dc09fbaf9")
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$jar = Join-Path $root "target/catalog-service-0.0.1-SNAPSHOT.jar"
if (!(Test-Path -LiteralPath $jar)) { throw "Run the complete isolated Maven package recipe first" }
$contextPath = Join-Path ([IO.Path]::GetTempPath()) ("catalog-release-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $contextPath | Out-Null
Copy-Item -LiteralPath $jar -Destination (Join-Path $contextPath "catalog-service.jar")
Copy-Item -LiteralPath (Join-Path $root "docker/entrypoint.sh") -Destination $contextPath
Copy-Item -LiteralPath (Join-Path $root "docker/Dockerfile.release") -Destination (Join-Path $contextPath "Dockerfile")
$revision = git -C $root rev-parse HEAD
$jarHash = (Get-FileHash -LiteralPath $jar -Algorithm SHA256).Hash.ToLowerInvariant()
docker build --build-arg "RUNTIME_BASE=$RuntimeBase" --build-arg "SOURCE_REVISION=$revision" --build-arg "JAR_SHA256=$jarHash" -t $Tag $contextPath
if ($LASTEXITCODE -ne 0) { throw "Docker build failed" }
Write-Output "Build context retained for inspection: $contextPath"
