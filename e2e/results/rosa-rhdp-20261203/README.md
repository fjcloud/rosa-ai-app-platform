# ROSA RHDP lab preflight · 3 December 2026

Tested from the assigned bastion with the actual lab AWS session and the ROSA
Card Scout branch at `12ba7ee`. RHDP returned a Showroom, WeTTY returned HTTP
200, and the supplied OpenShift administrator could sign in.

| Check | Result |
| --- | --- |
| OpenShift preflight | ROSA HCP completed release `4.19.54`; the guide requires `4.22+`. The version gate stopped before operator installation. `rosa list upgrades` listed only `4.19.55`. |
| Worker baseline | Two Ready `m6a.xlarge` workers. EBS `gp3-csi` was the default storage class. |
| Worker subnet and T4 | The existing worker subnet was in `us-east-1c`, where EC2 lists `g4dn.2xlarge`. The G/VT On-Demand quota was 768 vCPUs. Launch capacity was not tested. |
| ROSA ownership discovery | The HCP API omitted `aws.account_id`. The installer role ARN matched the AWS caller; the billing account differed. The corrected helper identified the cluster and region on the same bastion. |
| Bedrock discovery | `get-inference-profile` returned `ACTIVE` for `us.amazon.ergo-1.0`. |
| Bedrock requests | `Converse` rejected US Ergo, Global Ergo, in-Region Nova Micro and in-Region Nova Lite. Each response reported an explicit service control policy deny on `bedrock:InvokeModel`. |
| Bedrock bearer | The Chat Completions test returned HTTP 401 with the same SCP denial. The updated provider helper reported the policy failure without printing the AWS principal or credentials. |

Full validation needs a compatible ROSA cluster and an AWS lab identity
allowed to invoke Ergo. Operator installation, additional worker creation,
MaaS, Dev Spaces, app generation and the MCP flow remain untested on this
assignment.
