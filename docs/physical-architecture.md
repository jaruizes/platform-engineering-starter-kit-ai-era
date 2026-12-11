# Physical architecture

Where the platform runs today. The kit runs on **AWS only**: `make up` creates the infrastructure with OpenTofu and installs the platform on it; `make down` removes everything. How to run it, cost and security are in [`bootstrap/aws/README.md`](../bootstrap/aws/README.md). The responsibilities behind each component are in the [logical architecture](logical-architecture.md).

## AWS infrastructure

```mermaid
flowchart TB
  user["Presenter, attendees and their agents<br/>(allowed addresses only: ALLOWED_CIDRS)"]
  ws["Presenter's workstation<br/>OpenTofu · AWS CLI · kubectl · helm · docker buildx"]

  subgraph aws["AWS account · one region (eu-west-1 by default)"]
    alb["Application Load Balancer<br/>one HTTPS listener per port<br/>certificate signed by the kit's CA, in ACM"]
    ecr[("ECR<br/>platform images · service images")]
    subgraph vpc["VPC · two zones · one NAT gateway"]
      subgraph eks["EKS · managed node group<br/>4 × m7g.large (Graviton) by default · EBS CSI · Pod Identity"]
        nodes["Platform workloads<br/>(NodePorts 30007…30300)"]
      end
    end
  end

  user -->|HTTPS| alb
  alb -->|NodePorts| nodes
  ws -->|"tofu apply · kubectl/helm<br/>(API endpoint restricted to allowed addresses)"| eks
  ws -->|"docker buildx push"| ecr
  ecr -->|pull| nodes
  nodes -->|"CI runner pushes service images<br/>(Pod Identity role)"| ecr
```

| Resource | Created by | Notes |
|---|---|---|
| VPC, subnets, NAT gateway | [`main.tf`](../bootstrap/aws/main.tf) | Two availability zones, one NAT gateway |
| EKS cluster and node group | [`main.tf`](../bootstrap/aws/main.tf) | `node_count` (default 4), `node_instance_types` (default `m7g.large`), 50 GB disks; Pod Identity instead of IRSA |
| ECR repositories | [`main.tf`](../bootstrap/aws/main.tf) | `platform-mcp`, `platform-api`, `platform-agent`, `portal`, `ci-runner`, `services` |
| Load balancer and certificate | [`main.tf`](../bootstrap/aws/main.tf) | Only `ALLOWED_CIDRS`; certificate from a CA kept in `bootstrap/aws/.state` |
| OpenTofu state, CA, tokens | [`up.sh`](../bootstrap/aws/up.sh) | Local to the workstation in `bootstrap/aws/.state` (one presenter per platform) |

## Workloads in the cluster

```mermaid
flowchart LR
  subgraph ps["namespace platform-system"]
    portal["portal<br/>Backstage :7007"]
    console["platform-console :8080"]
    mcp["platform-mcp :8081"]
    api["platform-api :8083"]
    kc["keycloak :8180"]
    gitea["gitea :3000"]
    runner["platform-ci-runner<br/>Gitea Actions"]
    falkor["falkordb"]
  end
  subgraph argocd["namespace argocd"]
    argo["Argo CD :8082<br/>ApplicationSet services"]
  end
  subgraph quality["namespace quality"]
    sonar["sonarqube"]
  end
  subgraph agents["namespace platform-agents"]
    jobs["platform agent Jobs<br/>one per task"]
  end
  subgraph cp["crossplane-system · kyverno"]
    xp["Crossplane v2 + functions"]
    ky["Kyverno"]
  end
  subgraph envs["namespaces env-*"]
    svc["SpringService · App<br/>PostgresDatabase · MessageBroker"]
  end

  portal & mcp & console --> api
  api --> kc & gitea & falkor & sonar
  api -->|creates| jobs
  api -->|composite resources| xp
  xp --> svc
  gitea --> runner --> sonar
  gitea --> argo --> svc
  jobs -->|pull requests| gitea
```

### Exposed ports

The load balancer listens on the same port as each service and forwards to its NodePort. `make info` prints the full URLs.

| Port | Service | NodePort | Purpose |
|---|---|---|---|
| 7007 | Developer portal (Backstage) and portal MCP actions | 30007 | People; agents read context |
| 8080 | Platform console | 30080 | Read-only dashboard, metrics in Prometheus format |
| 8081 | Platform MCP server | 30081 | Agents act (OAuth with Keycloak) |
| 8083 | Platform API | 30083 | `platformctl`, and the portal and MCP server inside the cluster |
| 8180 | Keycloak | 30180 | Sign-in for people and agents |
| 3000 | Gitea | 30300 | Repositories created by Golden Paths and agents |
| 8082 | Argo CD | 30082 | GitOps of the service repositories |

SonarQube and FalkorDB are not exposed: reach them with `kubectl port-forward` (`make graph-ui` for FalkorDB).

### Storage and state

| What | Where |
|---|---|
| Git repositories (services, platform repository) | Gitea volume (EBS, `gp3`) |
| Quality analyses | SonarQube volume (EBS) |
| Databases and brokers requested by teams | Volumes in their `env-*` namespace (EBS) |
| Approvals and the audit trail | Kubernetes objects in `platform-system`, protected by Kyverno |
| People, teams and agents | Keycloak in development mode: the realm is imported on every start, sessions do not survive a restart |
| Platform agents' model access | Secret `platform-agents-model` (Anthropic API key or Amazon Bedrock) |

## Installation sequence

```mermaid
sequenceDiagram
  autonumber
  participant WS as Workstation (make up)
  participant AWS as AWS
  participant K as EKS cluster
  WS->>AWS: OpenTofu: VPC, EKS, ECR, load balancer (~20 min)
  WS->>K: aws eks update-kubeconfig, gp3 storage class
  WS->>K: Crossplane, Kyverno, composition functions (helm)
  WS->>K: Golden Path XRDs, policies, capabilities, SonarQube
  WS->>K: Keycloak (realm and branded theme), FalkorDB
  WS->>AWS: build and push platform API, agent runner, MCP server images
  WS->>K: platform API, console, MCP server
  WS->>K: Gitea, seed repositories and accounts
  WS->>K: Gitea Actions runner, Argo CD
  WS->>AWS: build and push the portal image
  WS->>K: portal, then print the summary (make info)
```

The steps are in [`bootstrap/aws/up.sh`](../bootstrap/aws/up.sh) and [`bootstrap/install.sh`](../bootstrap/install.sh). The manifests use placeholder addresses (`http://localhost:<port>`) that the installer and the portal start script rewrite to the load balancer address.
