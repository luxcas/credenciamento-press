# syntax=docker/dockerfile:1
ARG VARNISH_VERSION=8.0
FROM varnish:${VARNISH_VERSION}

LABEL maintainer="Lucas Aquino <luxcas@gmail.com>" \
      org.label-schema.name="credenciamento-press-ambiente-varnish" \
      org.label-schema.description="credenciamento-press-ambiente Varnish image." \
      org.label-schema.vendor="Lucas Aquino"

COPY etc/varnish.vcl /etc/varnish/default.vcl
