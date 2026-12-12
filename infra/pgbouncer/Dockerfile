# syntax=docker/dockerfile:1.7
# PgBouncer built from Alpine's own package, so the image comes from the official alpine base and
# Alpine's signed repository instead of a third-party Docker Hub image.
# 1.21 or newer is required: max_prepared_statements in transaction mode (psycopg 3 prepares
# statements on the server after a few executions).
FROM alpine:3.22@sha256:49340b346798875b5592e5d420241f2f9cfba5f47e62ebb1446a1b34734e898f
RUN apk upgrade --no-cache && apk add --no-cache "pgbouncer~=1.24"
# uid 70 matches the postgres user in postgres:17-alpine.
USER 70:70
EXPOSE 6432
ENTRYPOINT ["/usr/bin/pgbouncer"]
CMD ["/etc/pgbouncer/pgbouncer.ini"]
