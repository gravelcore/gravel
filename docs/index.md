# Gravel

> **A Python-native AWS operations framework.**  
> Turn AWS operational tasks into discoverable, reusable modules

---

## What is Gravel?

Gravel is a Python framework for AWS operational tasks — inspecting, listing, auditing, reporting, and managing cloud resources. Every operation is a single Python class with a `@module` decorator. The framework handles **validation, error handling, logging, credentials, and output formatting** 

```python
from gravel import Gravel

g = Gravel(region="ap-south-1")
result = g.execute("ec2.describe_instances", state="running")

if result.status == "success":
    for inst in result.data["instances"]:
        print(f"{inst['instance_id']}  {inst['state']}")
```

Or from the CLI:

```bash
gravel --region ap-south-1 run ec2.describe_instances --param state=running
```

---

## The Problem Gravel Solves

Every developer who works with AWS has written the same scripts over and over:

- A script to list EC2 instances with filters
- A script to find unattached EBS volumes
- A script to check S3 bucket permissions
- A script to inspect IAM policies

**Each script reimplements:**
- AWS session and credential management
- Parameter validation
- Error handling (`try/except` every time)
- Logging
- Output formatting

While you can wrap boto3 calls in reusable functions, each one tends to have its own convention for parameters, error handling, and output format. Gravel standardizes this by providing a single framework where every operation follows the same pattern — and can be discovered, inspected, and executed via both Python API and CLI without manually importing each function.

---

## Key Features

| Feature | What it means |
|---|---|
| **Discoverable** | `gravel list` shows every available operation. `gravel info` shows parameters, types, and defaults. |
| **Validated** | Parameters are type-checked via Pydantic at the module boundary. Wrong types produce clean errors. |
| **Structured results** | Every execution returns `ExecutionResult` — status, data, error, duration, execution ID. Never an unhandled exception. |
| **Clean errors** | No tracebacks leak to the user. Engine catches everything and returns a structured error message. |
| **Execution history** | Pass `log=True` or `--log` to save an execution result to a local SQLite database. |
| **Dry-run** | Every mutating module supports `--dry-run`. See what would happen before doing it. |
| **JSON output** | All commands support `--json` for scripting and piping (`gravel run ec2.describe_instances --json \| jq`). |
| **CLI + Python API** | Same engine, two interfaces. Use the CLI for quick tasks, the Python API for scripting. |
| **Extensible** | Write custom modules with `@module` decorator. Share via `pip install`. |
| **One credential path** | Set region/profile once. Every module uses the same AWS session. |

---

## Quick Start

### Installation

Gravel is available on [PyPI](https://pypi.org/project/gravel-aws/). Install it with:

```bash
$ pip install gravel-aws
```

Or install from source for development:

```bash
# Clone the repo
$ git clone https://github.com/gravelcore/gravel.git
$ cd gravel/

# Create a virtual env
$ python3 -m venv .venv && source .venv/bin/activate

# Install in development mode
$ pip install -e .
```

**Prerequisites:** Python 3.11+ and AWS credentials configured via `aws configure`, environment variables, or IAM role.

### List available operations

```bash
gravel list
```

### Learn what a module does

```bash
gravel info ec2.describe_instances
```

Shows description and all parameters with types and defaults.

### Run a read-only operation

```bash
gravel --region ap-south-1 run ec2.describe_instances --param state=running
```

### Dry-run before mutating

```bash
gravel --region ap-south-1 run ec2.terminate_instances --dry-run --param instance_ids='["i-abc"]'
```

### JSON output for scripting

```bash
gravel --region ap-south-1 run ec2.describe_instances --json | jq '.data.instances[].instance_id'
```

### Save execution history

Pass `--log` to store the result in a local SQLite database:

```bash
gravel --region ap-south-1 run ec2.describe_instances --param state=running --log
```

The same is available from Python with `log=True`:

```python
result = g.execute("ec2.describe_instances", state="running", log=True)
```

Logging is off by default. The database is created only when a result is actually
recorded.

### Use from Python

```python
from gravel import Gravel
g = Gravel(region='ap-south-1')
r = g.execute('ec2.describe_instances', state='running')
print(f'Found {r.data[\"total_count\"]} running instances')
```

### ExecutionResult output

Every call to `g.execute()` returns an `ExecutionResult`. Errors are returned in the
result rather than raised, so always check `status` before using `data`.

| Field | Type | Description |
|---|---|---|
| `execution_id` | `str` | Unique ID for this execution, e.g. `"grv-6e95d578438c"`. |
| `module_name` | `str` | The module that was executed, e.g. `"ec2.describe_instances"`. |
| `status` | `str` | Either `"success"` or `"error"`. |
| `data` | `dict \| None` | The module's output on success; `None` on error. |
| `error` | `str \| None` | The error message on failure; `None` on success. |
| `duration_ms` | `float` | Execution time in milliseconds. |
| `params` | `dict` | The parameters that were passed to the module. |
| `dry_run` | `bool` | Whether this execution was a dry run. |

A successful result looks like this:

```python
{
    "execution_id": "grv-6e95d578438c",
    "module_name": "ec2.describe_instances",
    "status": "success",
    "data": {
        "instances": [
            {
                "instance_id": "i-0abc123",
                "state": "running",
                # ...other instance fields...
            }
        ],
        "total_count": 1,
    },
    "error": None,
    "duration_ms": 142.37,
    "params": {"state": "running"},
    "dry_run": False,
}
```

A failed result has `data=None` and an error message:

```python
{
    "execution_id": "grv-6e95d578438c",
    "module_name": "ec2.describe_instances",
    "status": "error",
    "data": None,
    "error": "An error occurred (UnauthorizedOperation) when calling the DescribeInstances operation",
    "duration_ms": 88.10,
    "params": {"state": "running"},
    "dry_run": False,
}
```

Typical usage:

```python
result = g.execute("ec2.describe_instances", state="running")

if result.status == "success":
    for inst in result.data["instances"]:
        print(f"{inst['instance_id']}  {inst['state']}")
else:
    print(f"{result.module_name} failed: {result.error}")
    print(f"Execution ID: {result.execution_id}")
```

A few details:

- `data` is `None` whenever `status == "error"`, and `error` is `None` whenever `status == "success"`.
- `duration_ms` measures the module's `execute()` call, not import or discovery time.
- `params` echoes the parameters passed to the module.
- A module-not-found error returns `execution_id=""`.

### Execution history

When `log=True` (or `--log`), Gravel writes one row per execution to SQLite.
Successes, validation failures, runtime errors, and dry runs are all recorded.
Module-not-found results are not recorded.

Default database location:

```text
~/.local/state/gravel/history.db
```

If `XDG_STATE_HOME` is set, the path is:

```text
$XDG_STATE_HOME/gravel/history.db
```

Override it with the `GRAVEL_LOG_DB` environment variable, or from Python:

```python
g = Gravel(region="ap-south-1", log=True, log_db="/path/to/history.db")
```

The `execution_history` table stores:

- `execution_id`
- `module_name`
- `status`
- `data_json`
- `error`
- `duration_ms`
- `params_json`
- `dry_run`
- `created_at`

History writing never changes the outcome of an execution. If SQLite is
unavailable or the path is unwritable, Gravel logs a warning and still returns
the normal `ExecutionResult`.

Sensitive fields are removed before a record is written. This includes private
keys (`key_material`), object contents (`data_base64`), presigned URLs, and
arbitrary policy/item payloads. Recognizable secret formats in other strings are
redacted as well. The `ExecutionResult` returned to your code is unchanged; only
the history row is redacted.

The database file is created with owner-only permissions (`0600`), and any
directories Gravel creates for the default history path use `0700` where the
platform supports POSIX permissions.

If you used an older Gravel build that stored unredacted history, Gravel will
scrub existing records the first time the database is opened by this version.
Rotate any credentials that may already have been exposed.

---

## Available Modules

### EC2 (27 modules)

| Category | Modules |
|---|---|
| **Instances** | `describe_instances`, `describe_instances_in_detail`, `describe_instance_types`, `describe_instance_status`, `start_instances`, `stop_instances`, `reboot_instances`, `terminate_instances`, `run_instances` |
| **Key Pairs** | `describe_key_pairs`, `create_key_pair`, `delete_key_pair`, `import_key_pair` |
| **Regions & AZs** | `describe_regions`, `describe_availability_zones` |
| **Security Groups** | `describe_security_groups`, `create_security_group`, `delete_security_group`, `authorize_security_group_ingress`, `authorize_security_group_egress`, `revoke_security_group_ingress`, `revoke_security_group_egress` |
| **Elastic IPs** | `describe_addresses`, `allocate_address`, `release_address`, `associate_address`, `disassociate_address` |

### S3 (33 modules)

| Category | Modules |
|---|---|
| **Buckets** | `list_buckets`, `describe_buckets`, `create_bucket`, `delete_bucket` |
| **Uploading** | `upload_file`, `upload_fileobj`, `upload_part` |
| **Downloading** | `list_objects`, `get_object`, `download_file`, `download_fileobj` |
| **Transfer Config** | `create_multipart_upload`, `complete_multipart_upload`, `abort_multipart_upload`, `list_multipart_uploads` |
| **Presigned URLs** | `generate_presigned_url`, `generate_presigned_urls_for_list` |
| **Policies** | `get_bucket_policy`, `put_bucket_policy`, `delete_bucket_policy` |
| **Permissions** | `get_bucket_acl`, `put_bucket_acl`, `check_bucket_permissions` |
| **Static Website** | `configure_bucket_for_static_website` |
| **CORS** | `get_bucket_cors`, `put_bucket_cors`, `delete_bucket_cors` |
| **Multi-Region AP** | `create_multi_region_access_point`, `describe_multi_region_access_points`, `delete_multi_region_access_point` |
| **PrivateLink** | `create_vpc_origin`, `describe_vpc_origins`, `delete_vpc_origin` |

### DynamoDB (11 modules)

| Category | Modules |
|---|---|
| **Tables** | `list_tables`, `describe_table`, `create_table`, `update_table`, `delete_table` |
| **Items** | `put_item`, `get_item`, `update_item`, `delete_item` |
| **Querying** | `query`, `scan` |

**Total: 71 modules** and growing.

---

## Writing Custom Modules

Creating a custom AWS operation is three steps:

### 1. Create a file anywhere under `gravel/modules/`

```python
# gravel/modules/ec2/checks/has_tag.py

from gravel.core import Module, module


@module(
    name="ec2.has_tag",
    description="Check if an EC2 instance has a specific tag",
    tags=["ec2", "checks"],
)
class HasTag(Module):
    """Check if an EC2 instance has a given tag key=value.

    Parameters:
        instance_id: The EC2 instance ID to check.
        tag_key: The tag key to look for.
        tag_value: The expected tag value.
    """

    instance_id: str
    tag_key: str
    tag_value: str

    def execute(self, ctx) -> dict:
        ec2 = ctx.aws.client("ec2")
        response = ec2.describe_instances(InstanceIds=[self.instance_id])

        instance = response["Reservations"][0]["Instances"][0]
        tags = {t["Key"]: t["Value"] for t in instance.get("Tags", [])}

        actual_value = tags.get(self.tag_key)
        return {
            "instance_id": self.instance_id,
            "tag_key": self.tag_key,
            "expected": self.tag_value,
            "actual": actual_value,
            "has_match": actual_value == self.tag_value,
        }
```

### 2. It's automatically discovered

```bash
gravel list              # → ec2.has_tag appears automatically
gravel info ec2.has_tag  # → shows params, types, defaults
```

### 3. Run it

```bash
gravel run ec2.has_tag \
  --param instance_id=i-0abcd1234 \
  --param tag_key=Environment \
  --param tag_value=production
```

Or from Python:

```python
result = g.execute("ec2.has_tag",
    instance_id="i-0abcd1234",
    tag_key="Environment",
    tag_value="production",
)
print(result.data["has_match"])  # True or False
```

### Using custom modules in your project

Put your custom modules in a `gravel_modules/` directory at the root of your project — no packaging or `pyproject.toml` changes needed:

```text
my_webapp/
├── app/
│   └── main.py
└── gravel_modules/
    └── billing/
        └── tag_cost_center.py
```

Any `.py` file under `gravel_modules/` (including nested directories, with or without `__init__.py` files) is discovered automatically by both the Python API and the CLI when run from the project root:

```bash
gravel list                       # → billing.tag_cost_center appears
gravel run billing.tag_cost_center --param resource_arn=... --param cost_center=eng
```

```python
from gravel import Gravel

g = Gravel()                      # discovers built-ins + ./gravel_modules
result = g.execute("billing.tag_cost_center", resource_arn="...", cost_center="eng")
```

For modules stored elsewhere, pass `modules_path` when creating `Gravel` (a single directory or a sequence of directories; relative paths resolve from the current directory). Providing `modules_path` replaces the default `./gravel_modules` and `GRAVEL_MODULES_PATH` lookup for that instance:

```python
g = Gravel(modules_path="./my_modules")
g = Gravel(modules_path=["./my_modules", "/srv/shared/gravel_modules"])
```

You can also use the `GRAVEL_MODULES_PATH` environment variable for the CLI or Python API (one or more directories separated by `os.pathsep`):

```bash
export GRAVEL_MODULES_PATH=/srv/shared/gravel_modules
```

The CLI accepts repeatable `--modules-path` options:

```bash
gravel --modules-path ./my_modules list
gravel --modules-path ./mods-one --modules-path ./mods-two list
```

Or scan explicitly from Python:

```python
g = Gravel(auto_discover=False)
g.discover_paths("/srv/shared/gravel_modules")  # scan filesystem directories
g.discover("my_app.gravel_modules")             # scan an importable package
g.register(MyModuleClass)                       # register one @module class directly
```

#### Distributing a module package (optional)

If you want to publish reusable modules as a separately installed pip package (instead of keeping them in the project's `gravel_modules/`), you can advertise the package via a `gravel.modules` entry point in that package's `pyproject.toml`:

```toml
[project.entry-points."gravel.modules"]
my_app = "my_app.gravel_modules"
```

Then `pip install -e .` (or install the published package) makes its modules available to the `gravel` CLI and `Gravel()` from any working directory. This is entirely optional.

Discovery behavior:

- Each `Gravel` instance has its own isolated registry; modules discovered by one instance are not leaked into another.
- Duplicate module names raise `DuplicateModuleError` when registered explicitly; during discovery the first registration wins and a warning is logged.
- Broken imports and invalid plugin entry points are logged as warnings instead of being silently skipped.

### Features

- **Auto-discovery** — `gravel list` finds it immediately
- **Self-documenting** — `gravel info` shows parameters, types, and defaults
- **Type validation** — Pydantic validates inputs automatically
- **Structured errors** — Never raises; always returns `ExecutionResult`
- **Dry-run support** — `ctx.dry_run` is always available
- **CLI for free** — No CLI code needed; every module is a `gravel run` command
- **Execution tracing** — Every call gets an execution ID and duration

---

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
gravel list              # Table output
gravel list --json       # JSON output for scripting
```

### `gravel info`

```bash
gravel info ec2.describe_instances       # Human-readable
gravel info ec2.describe_instances --json # Machine-readable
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

---

## Credential Resolution

Gravel delegates entirely to boto3's credential chain:

1. **Environment variables** — `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`
2. **`~/.aws/credentials`** — the `[default]` profile or a named profile
3. **`~/.aws/config`** — region and credential settings
4. **IAM role** — if running on EC2, ECS, or Lambda
5. **SSO** — if configured via `aws configure sso`

---

## Contributing

Contributions are welcome! Here's how to get started:

```bash
# Clone the repository
git clone https://github.com/gravelcore/gravel.git
cd gravel

# Install in development mode
pip install -e .

# Run tests
pytest
```

### Adding a new module

1. Create a `.py` file under the appropriate category in `gravel/modules/`
2. Use the `@module` decorator with a name, description, and tags
3. Inherit from `Module`, declare typed parameters, implement `execute()`
4. Submit a pull request

---

## License

[MIT](https://github.com/gravelcore/gravel/blob/main/LICENSE) — see the LICENSE file for details.