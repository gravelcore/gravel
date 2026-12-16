# Getting Started

## Installation

Install the latest release from [PyPI](https://pypi.org/project/gravel-aws/):

```bash
pip install gravel-aws
```

Or install from source for development:

```bash
git clone https://github.com/gravelcore/gravel.git
cd gravel
pip install -e .
```

Verify the installation works:

```bash
gravel list
```

## Prerequisites

- Python 3.11+
- AWS credentials configured (one of):
  - `aws configure` (recommended)
  - Environment variables: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`
  - IAM role (if running on EC2/ECS/Lambda)

## Custom Modules

Put your own `@module`-decorated classes in a `gravel_modules/` directory at your project root. Both the CLI and Python API discover them automatically when run from the project root — no packaging or `pyproject.toml` changes are needed:

```text
my_project/
└── gravel_modules/
    └── billing/
        └── tag_cost_center.py
```

For a different directory, pass `modules_path` to `Gravel` or use the `GRAVEL_MODULES_PATH` environment variable / CLI `--modules-path` option:

```python
from gravel import Gravel

g = Gravel(modules_path="./my_modules")
g = Gravel(modules_path=["./my_modules", "/srv/shared/gravel_modules"])
```

```bash
GRAVEL_MODULES_PATH=/srv/shared/gravel_modules gravel list
gravel --modules-path ./my_modules list
```

See [Writing Custom Modules](index.md#writing-custom-modules) in the overview for details, including optional entry-point plugin packaging.

## Quick Start

### 1. List available modules

```bash
gravel list
```

### 2. Learn about a module

```bash
gravel info ec2.describe_instances
```

This shows:
- Description of what it does
- All parameters with their types and defaults

### 3. Run a read-only module

```bash
gravel --region ap-south-1 run ec2.describe_instances --param state=running
```

### 4. Dry-run before making changes

Always dry-run mutating operations first:

```bash
gravel --region ap-south-1 run ec2.terminate_instances --dry-run --param instance_ids='["i-abc"]'
```

### 5. Output as JSON

Pipe to `jq` or other tools:

```bash
gravel --region ap-south-1 run ec2.describe_instances --json | jq '.data.total_count'
```

### 6. Use the Python API

```python
from gravel import Gravel

g = Gravel(region="ap-south-1")
g.discover("gravel.modules")

# Execute a module
result = g.execute("ec2.describe_instances", state="running")

# Always check status
if result.status == "success":
    for inst in result.data["instances"]:
        print(f"{inst['instance_id']}  {inst['state']:10}  {inst['instance_type']}")
    print(f"\nTotal: {result.data['total_count']}")
else:
    print(f"Error: {result.error}")
```

To save the result to the local SQLite history:

```python
result = g.execute("ec2.describe_instances", state="running", log=True)
```

Logging is off by default. The database defaults to
`~/.local/state/gravel/history.db` and can be overridden with `GRAVEL_LOG_DB`.
Sensitive values such as private key material, object contents, and presigned
URLs are removed before being stored.

## CLI Reference

```bash
gravel [OPTIONS] COMMAND [ARGS]...

Global options:
  --region TEXT        Default AWS region
  --profile TEXT       Default AWS profile
  --modules-path PATH  Directory containing custom modules (repeatable)

Commands:
  list              List all registered modules
  info <module>     Show detailed module information
  run <module>      Execute a module
```

### `gravel list`

```bash
gravel list
gravel list --json        # JSON output for scripting
```

### `gravel info`

```bash
gravel info ec2.describe_instances
gravel info ec2.describe_instances --json
```

### `gravel run`

```bash
gravel run <module_name> [OPTIONS]

Options:
  -p, --param KEY=VAL    Parameter (can be repeated)
  --dry-run              Simulate without making changes
  --region TEXT          AWS region override
  --profile TEXT         AWS profile override
  --log                  Save the execution to local SQLite history
  --json                 JSON output
```

## Credential Resolution

Gravel delegates entirely to boto3's credential chain:

1. **Environment variables** — `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`
2. **`~/.aws/credentials`** — the `[default]` profile or a named profile
3. **`~/.aws/config`** — region and credential settings
4. **IAM role** — if running on EC2, ECS, or Lambda
5. **SSO** — if configured via `aws configure sso`
