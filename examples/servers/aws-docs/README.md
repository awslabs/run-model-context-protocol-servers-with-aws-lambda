# AWS Documentation Remote MCP Server

This remote MCP server wraps the [AWS Documentation MCP server](https://github.com/awslabs/mcp/tree/main/src/aws-documentation-mcp-server)
(`awslabs.aws-documentation-mcp-server`), a stdio-based MCP server, in a Lambda function.
It provides tools to search, read, and get recommendations from AWS documentation.

- Language: Python
- Transport: Custom Streamable HTTP transport with SigV4 support
- Authentication: AWS IAM
- Endpoint: Lambda Function URL

### Deploy

```bash
uv pip install -r requirements.txt

cdk deploy --app 'python3 cdk_stack.py'
```

See the [development guide](/DEVELOP.md) for full instructions to deploy and run the examples in this repository.
