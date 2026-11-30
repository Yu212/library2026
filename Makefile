.PHONY: all image pdf typ typst image-typst test_pdf migrate-typst stat clean
IMAGE_TAG ?= library2026-typst:local
CONFIG_FILE ?= config.json
DOCKER_BUILD_FLAGS ?=
RUN = docker run --rm --network=none --user "$(shell id -u):$(shell id -g)" -e HOME=/tmp -v "$(CURDIR):/book" -w /book $(IMAGE_TAG)

all: pdf
image:
	docker build $(DOCKER_BUILD_FLAGS) -t $(IMAGE_TAG) .
pdf:
	$(RUN) python3 booklet/build.py --config "$(CONFIG_FILE)"
typ:
	$(RUN) python3 booklet/build.py --config "$(CONFIG_FILE)" --source-only
typst: pdf
image-typst: image
ifneq ($(and $(filter test_pdf,$(MAKECMDGOALS)),$(TOC)),)
$(error 目次は本文から生成します。TOC は指定できません)
endif
test_pdf: pdf
migrate-typst:
	$(RUN) python3 booklet/manuscript.py "$(INPUT)" "$(OUTPUT)"
stat:
	@python3 booklet/build.py --stat
clean:
	rm -rf build
