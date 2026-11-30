.PHONY: all image pdf test_pdf tex stat clean
IMAGE_TAG ?= library2026-pdf:local
CONFIG_FILE ?= config.json
DOCKER_BUILD_FLAGS ?=
RUN = docker run --rm --network=none --user "$(shell id -u):$(shell id -g)" -e HOME=/tmp -v "$(CURDIR):/book" -w /book $(IMAGE_TAG)
all: pdf
image:
	docker build $(DOCKER_BUILD_FLAGS) -t $(IMAGE_TAG) .
pdf:
	$(RUN) python3 booklet/build.py --config $(CONFIG_FILE)
test_pdf:
	$(RUN) python3 booklet/build.py --config $(CONFIG_FILE) --fast $(if $(TOC),--toc "$(TOC)",)
tex:
	python3 booklet/build.py --config $(CONFIG_FILE) --tex
stat:
	python3 booklet/build.py --stat
clean:
	rm -rf build

.PHONY: image-typst typst migrate-typst
TYPST_IMAGE_TAG ?= library2026-typst:local
TYPST_RUN = docker run --rm --network=none --user "$(shell id -u):$(shell id -g)" -e HOME=/tmp -v "$(CURDIR):/book" -w /book $(TYPST_IMAGE_TAG)
image-typst:
	docker build $(DOCKER_BUILD_FLAGS) -f Dockerfile.typst -t $(TYPST_IMAGE_TAG) .
typst:
	$(TYPST_RUN) python3 booklet/build_typst.py --config "$(CONFIG_FILE)"
migrate-typst:
	$(TYPST_RUN) python3 booklet/migrate_typst.py "$(INPUT)" "$(OUTPUT)"
