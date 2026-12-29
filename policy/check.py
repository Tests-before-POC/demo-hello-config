"""Policy checks for promotion pull requests. Usage: check.py <allowed-registry-prefix>"""
import pathlib
import re
import subprocess
import sys

import yaml

STAGE = {"test": "dev", "uat": "staging", "prod": "prod"}
PREVIOUS = {"uat": "test", "prod": "uat"}


def run(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def check_image(env, image, base, was_in_previous):
    """was_in_previous(env, digest) tells whether main ever ran the digest in that environment."""
    errors = []
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", str(image.get("digest", ""))):
        errors.append("image must be referenced by a sha256 digest")
    expected = f"{base}/demo-container-{STAGE[env]}/hello-service"
    if image.get("repository") != expected:
        errors.append(f"repository is {image.get('repository')}, expected {expected}")
    if env in PREVIOUS and not was_in_previous(PREVIOUS[env], str(image.get("digest"))):
        errors.append(f"digest never ran in {PREVIOUS[env]}")
    return errors


def check_manifests(docs):
    errors = []
    for doc in filter(None, docs):
        if doc["kind"] != "Deployment":
            continue
        pod = doc["spec"]["template"]["spec"]
        if not pod.get("securityContext", {}).get("runAsNonRoot"):
            errors.append("pod must run as non-root")
        for c in pod["containers"]:
            if "@sha256:" not in c["image"]:
                errors.append(f"{c['name']}: image without digest")
            if not {"cpu", "memory"} <= set(c.get("resources", {}).get("limits", {})):
                errors.append(f"{c['name']}: cpu and memory limits are required")
            sc = c.get("securityContext", {})
            if sc.get("privileged") or sc.get("allowPrivilegeEscalation") is not False:
                errors.append(f"{c['name']}: privilege escalation must be off")
    return errors


def ran_on_main(env, digest):
    return digest in run("git", "log", "origin/main", "-p", "--format=", "--", f"envs/{env}/image.yaml")


def main(base):
    failed = False
    for file in sorted(pathlib.Path("envs").glob("*/image.yaml")):
        env = file.parent.name
        errors = check_image(env, yaml.safe_load(file.read_text())["image"], base, ran_on_main)
        rendered = run("helm", "template", "hello", "chart", "-f", "base/values.yaml",
                       "-f", f"envs/{env}/values.yaml", "-f", str(file))
        errors += check_manifests(yaml.safe_load_all(rendered))
        print(f"{env}: {'OK' if not errors else 'FAILED'}")
        for e in errors:
            print(f"::error file={file.as_posix()}::{env}: {e}")
        failed |= bool(errors)
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
