# 🚀 Deployment Guide for Fly.io

This guide will help you deploy the AI Travel Agent Streamlit app on Fly.io.

## Prerequisites

1. **Fly.io CLI**: Install from [fly.io/docs/hands-on/install-flyctl](https://fly.io/docs/hands-on/install-flyctl/)
2. **Docker**: Ensure Docker is installed and running
3. **API Keys**: You'll need the following API keys:
   - `OPENAI_API_KEY` - For OpenAI GPT models
   - `SERPAPI_API_KEY` - For flight/hotel search via SerpAPI
   - `SENDGRID_API_KEY` - For email functionality (optional)

## Quick Deployment

### 1. Login to Fly.io
```bash
fly auth login
```

### 2. Initialize Fly.io App (if first time)
```bash
fly launch --no-deploy
```
This creates the `fly.toml` configuration file.

### 3. Set Environment Variables (Secrets)
```bash
# Required API keys
fly secrets set OPENAI_API_KEY=your_openai_api_key_here
fly secrets set SERPAPI_API_KEY=your_serpapi_key_here

# Optional email functionality
fly secrets set SENDGRID_API_KEY=your_sendgrid_key_here

# Optional debug mode
fly secrets set DEBUG_BOOKING=0
```

### 4. Deploy the App
```bash
fly deploy
```

### 5. Open Your App
```bash
fly open
```

## Configuration Details

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | ✅ Yes | OpenAI API key for GPT models |
| `SERPAPI_API_KEY` | ✅ Yes | SerpAPI key for flight/hotel search |
| `SENDGRID_API_KEY` | ❌ No | SendGrid API key for email features |
| `DEBUG_BOOKING` | ❌ No | Set to "1" to enable booking debug logs |

### Fly.io Configuration

The `fly.toml` file configures:
- **App Name**: `ai-travel-agent` (change as needed)
- **Region**: `iad` (US East - change to your preferred region)
- **Resources**: 1 CPU, 1GB RAM (shared)
- **Port**: 8080 (internal), auto HTTPS
- **Health Checks**: Streamlit health endpoint
- **Auto-scaling**: Machines start/stop based on traffic

### Customization Options

#### Change App Name
```bash
# Edit fly.toml
app = "your-app-name"

# Or use fly launch with custom name
fly launch --name your-app-name
```

#### Change Region
```bash
# Edit fly.toml
primary_region = "lhr"  # London
# or "nrt" for Tokyo, "syd" for Sydney, etc.
```

#### Scale Resources
```bash
# Edit fly.toml vm section
[[vm]]
  cpu_kind = "shared"
  cpus = 2
  memory_mb = 2048
```

## Monitoring & Management

### View Logs
```bash
fly logs
```

### Check App Status
```bash
fly status
```

### Scale App
```bash
# Scale to 2 instances
fly scale count 2

# Scale memory
fly scale memory 2048
```

### SSH into Container
```bash
fly ssh console
```

## Troubleshooting

### Common Issues

1. **Build Failures**
   ```bash
   # Check build logs
   fly logs --build
   
   # Test locally
   docker build -t ai-travel-agent .
   docker run -p 8080:8080 ai-travel-agent
   ```

2. **App Won't Start**
   ```bash
   # Check runtime logs
   fly logs
   
   # Verify secrets are set
   fly secrets list
   ```

3. **Health Check Failures**
   - Ensure Streamlit is running on port 8080
   - Check that `/_stcore/health` endpoint is accessible
   - Verify no firewall issues

### Performance Optimization

1. **Enable Auto-scaling**
   ```toml
   # In fly.toml
   auto_stop_machines = true
   auto_start_machines = true
   min_machines_running = 0
   ```

2. **Use Shared CPU**
   ```toml
   # In fly.toml
   [[vm]]
     cpu_kind = "shared"  # Cheaper than dedicated
   ```

3. **Optimize Memory**
   - Start with 1GB RAM
   - Monitor usage with `fly status`
   - Scale up if needed

## Security Notes

- ✅ All API keys are stored as encrypted secrets
- ✅ App runs as non-root user in container
- ✅ HTTPS is enforced automatically
- ✅ Health checks prevent broken deployments
- ✅ Auto-scaling reduces attack surface

## Cost Optimization

- **Shared CPU**: Cheaper than dedicated
- **Auto-scaling**: Pay only for active usage
- **Minimal Resources**: Start with 1 CPU, 1GB RAM
- **Regional**: Choose closest region to reduce latency

## Support

- **Fly.io Docs**: [fly.io/docs](https://fly.io/docs)
- **Streamlit Docs**: [docs.streamlit.io](https://docs.streamlit.io)
- **Issues**: Check app logs with `fly logs`
