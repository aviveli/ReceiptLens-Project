# Desired monorepo structure

This is the target layout, not the current repository structure.

```text
Project-monorepo/
├── README.md
├── package.json               # Root scripts
├── pnpm-workspace.yaml        # JS Workspace config
├── .github/
│   ├── workflows/             # CI/CD workflows
│   └── CODEOWNERS
├── build/                     # Monorepo build configuration
│   ├── compose.yaml           # Docker compose configuration for integration
│   └── mise.toml / justfile   # one entry point for every task
│
├── openspec/                  # Specifications
├── docs/
│   ├── adr/                   # Decision records
│   ├── journal.md             # Journal of the team
│   ├── glossary.md            # Ubiquitous language of the domain
│   └── verifiability.md       # Indicate how each spec item can be verified
│
├── apps/
│   ├── web/                   # Next.js Application
│   │   ├── package.json
│   │   └── src/...
│   └── data-exploration/      # UI Application to explore dataset
│       ├── package.json
│       └── src/...
│
├── services/
│   ├── api1/                  # Python Microservice (Cloud Run or Docker)
│   │   ├── Dockerfile
│   │   ├── main.py
│   │   └── requirements.txt
│   └── api2/                  # Python Microservice (Cloud Run or Docker)
│       ├── Dockerfile
│       ├── main.py
│       └── requirements.txt
│
└── packages/                  # Shared JS/TS Libraries
    ├── ui/                    # Shared React UI components
    ├── ts-types/              # Shared Types (generated from API specs)
    └── configs/               # Shared ESLint/TSConfig
```
