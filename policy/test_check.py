import unittest

from check import check_image, check_manifests

D = "sha256:" + "a" * 64
B = "ghcr.io/x"


def img(stage, digest=D):
    return {"repository": f"{B}/demo-container-{stage}/hello-service", "digest": digest}


class ImageTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(check_image("test", img("dev"), B, None), [])
        self.assertEqual(check_image("prod", img("prod"), B, lambda e, d: e == "uat"), [])

    def test_tag_instead_of_digest(self):
        self.assertTrue(check_image("test", img("dev", "latest"), B, None))

    def test_wrong_stage_or_registry(self):
        self.assertTrue(check_image("test", img("prod"), B, None))
        self.assertTrue(check_image("test", img("dev"), "docker.cloudsmith.io/x", None))

    def test_skipped_environment(self):
        self.assertTrue(check_image("prod", img("prod"), B, lambda e, d: False))


class ManifestTest(unittest.TestCase):
    def test_unsafe_deployment(self):
        doc = {"kind": "Deployment", "spec": {"template": {"spec": {"containers": [{"name": "a", "image": "x:latest"}]}}}}
        self.assertEqual(len(check_manifests([doc])), 4)


if __name__ == "__main__":
    unittest.main()
