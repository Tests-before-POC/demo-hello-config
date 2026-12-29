# demo-hello-config

Desired state of `demo-hello-service`, one folder per environment. Argo CD pulls it from `main`.
Promotion = a pull request that changes `envs/<env>/image.yaml`. Images are referenced by digest only.
