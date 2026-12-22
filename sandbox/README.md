# Sandbox

Runs the skill on third-party projects in Docker: no network, read-only source, no credentials from the host, 4 GB and 2 CPUs. Project code is never executed.

```bash
docker build -t rf-sandbox sandbox
git clone --depth 1 https://github.com/spryker/robotframework-suite-tests sandbox/projects/robotframework-suite-tests
sandbox/analyze.sh robotframework-suite-tests     # inventory and graph
sandbox/static.sh robotframework-suite-tests      # manifest, next steps and report
```

Results are in `sandbox/out/NAME/`. `projects/` and `out/` are not versioned.
`analyze.sh` and `static.sh` never run project code.

## Harbor pilot

`harbor-app/` holds a local Harbor and `harbor-run/` the migration of one test. Neither is versioned. `robot-runner/` runs the original suites in a container with a virtual screen, because their setup runs `pkill chrome`.

```bash
docker compose -p harbor-sandbox -f harbor-app/harbor/docker-compose.yml start      # http://localhost:8088
docker build -t rf-robot-runner robot-runner && robot-runner/up.sh                  # watch at http://localhost:6080/vnc.html
docker compose -p harbor-sandbox -f harbor-app/harbor/docker-compose.yml stop; docker stop rf-robot
```

## Plone pilot

`plone-runner/` runs Plone 6.2.4 and its Robot suites in a container. `plone-run/` holds the migration of two suites and is not versioned.

```bash
docker build -t rf-plone-runner plone-runner
git clone --depth 1 --branch 6.2.4 https://github.com/plone/Products.CMFPlone projects/cmfplone
mkdir -p plone-run/migration/evidence && plone-runner/up.sh      # http://localhost:55001/plone
```

Name the installed package in the analysis: copy `plone/app/robotframework` out of the container and pass its parent folder with `--pythonpath`. Run the originals with `--robot "$PWD/plone-runner/robot.sh"`.

## Dental-appointment pilot

`dental-runner/` runs a React and Django application, its database and its Robot suites in containers. The application sends real mail, so its network has no way out and a fake mail server answers. `dental-run/` holds the migration of its 48 tests and is not versioned.

```bash
git clone https://github.com/shanebishop/dental-appointment projects/dental-appointment      # revision 3a26b16
docker build --build-context runner=dental-runner -t rf-dental-runner -f dental-runner/Dockerfile projects/dental-appointment
dental-runner/up.sh                                               # http://localhost, uses port 80
docker rm -f rf-dental-web rf-dental rf-dental-db; docker network rm rf-dental
```

Run the originals with `--robot "$PWD/dental-runner/robot.sh"`, and give the URLs of `robot/variables/__init__.py` with `--variable`.
