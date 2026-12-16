<div align="center">
  <h1>Gravel</h1>
  <p><strong>A Python-native AWS operations framework</strong></p>
  <p>Turn AWS operational tasks into discoverable, reusable modules —<br>no more ad-hoc boto3 scripts.</p>
  <p>
    <a href="https://docs.gravel.website/">Documentation</a> •
    <a href="https://docs.gravel.website/getting-started/">Getting Started</a> •
    <a href="#installation">Installation</a>
  </p>
  <br>
</div>

---

## Installation

Install from PyPI:

```bash
pip install gravel-aws
```

Or install from source for development:

```bash
git clone https://github.com/gravelcore/gravel.git
cd gravel
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

**Prerequisites:** Python 3.11+ and AWS credentials configured.

---

## Quick Start

List available operations:

```bash
gravel list
```

Run a read-only operation:

```bash
gravel --region ap-south-1 run ec2.describe_instances --param state=running
```

Or use the Python API:

```python
from gravel import Gravel

g = Gravel(region="ap-south-1")
result = g.execute("ec2.describe_instances", state="running")
```

---

## Documentation

The full usage guide — including CLI reference, Python API, execution history,
credential resolution, available modules, and writing custom modules — lives at:

**https://docs.gravel.website/**

- [Getting Started](https://docs.gravel.website/getting-started/)
- [Writing Custom Modules](https://docs.gravel.website/#writing-custom-modules)
- [EC2 Modules](https://docs.gravel.website/ec2/)
- [S3 Modules](https://docs.gravel.website/s3/)
- [DynamoDB Modules](https://docs.gravel.website/dynamodb/)

---

## License

MIT — see the [LICENSE](LICENSE) file for details.
