# A static HTTP health probe for the official distroless Dapr images.
FROM busybox:1.37.0-musl@sha256:5cec3fc171c87218698e85a52af7087de727372aae264a787b8112901a5b0092 AS probe
FROM daprio/daprd:1.18.4@sha256:1e218523a15be5be5f36d64aa33a40cbde8fbe963ba6122d42d9c9de5b24a372 AS sidecar
COPY --from=probe /bin/busybox /busybox
FROM daprio/placement:1.18.4@sha256:ec614eefbf6dd8153adc8163f67486092debc50c5fe8eedf48cfe2295e9e17e3 AS placement
COPY --from=probe /bin/busybox /busybox
FROM daprio/scheduler:1.18.4@sha256:ff8f98c68624421606ff1b2d660ed139187360adbee7f7f57ef5d268d1f447b8 AS scheduler
COPY --from=probe /bin/busybox /busybox
