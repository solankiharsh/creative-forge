# AWS Image Storage Configuration

## 📁 Current Storage Architecture

### **Local Development**
- **Location**: `server/user_data/files/`
- **Storage Type**: Local filesystem
- **Persistence**: ✅ Files persist across server restarts

### **AWS Deployed (DEV/PROD) - BEFORE Fix**
- **Location**: ECS Docker volume (ephemeral)
- **Storage Type**: Container volume
- **Persistence**: ❌ **Files are DELETED on:**
  - Container restarts
  - New deployments
  - ECS task stops/starts

### **AWS Deployed (DEV/PROD) - AFTER Fix**
- **Location**: AWS EFS (Elastic File System)
- **Storage Type**: Network file system
- **Persistence**: ✅ Files persist across all deployments and restarts
- **Mount Path**: `/app/user_data`

---

## 🔧 What Was Changed

### 1. **DEV Environment** (`deployment/terraform/dev/main.tf`)
- ✅ Added EFS module
- ✅ Configured volume with EFS integration
- ✅ Enabled transit encryption

### 2. **PROD Environment** (`deployment/terraform/prod/main.tf`)
- ✅ Enabled EFS module (was commented)
- ✅ Configured volume with EFS integration
- ✅ Updated USER_DATA_DIR from `./server/user_data` to `/app/user_data`
- ✅ Enabled transit encryption

---

## 🚀 Deployment Instructions

### **Step 1: Apply Terraform Changes**

```bash
# For DEV environment
cd deployment/terraform/dev
terraform init
terraform plan
terraform apply

# For PROD environment
cd deployment/terraform/prod
terraform init
terraform plan
terraform apply
```

### **Step 2: What Terraform Will Create**

1. **EFS File System**: Persistent network storage
2. **EFS Mount Targets**: Allows ECS tasks to connect to EFS
3. **Security Groups**: Controls access to EFS
4. **Updated ECS Task Definition**: Mounts EFS to containers

### **Step 3: Verify Deployment**

After deployment, verify images are persisting:

1. Upload an image to your canvas
2. Trigger a new deployment or container restart
3. Check if the image is still accessible

---

## 📊 Storage Comparison

| Feature | Local Dev | AWS (Before) | AWS (After - EFS) |
|---------|-----------|--------------|-------------------|
| Persistence | ✅ | ❌ | ✅ |
| Shared across containers | ❌ | ❌ | ✅ |
| Performance | Fast | Fast | Network latency |
| Cost | Free | Free | ~$0.30/GB/month |
| Backup | Manual | None | AWS managed |

---

## 🔒 Security Features

- **Transit Encryption**: All data in transit is encrypted (TLS)
- **IAM Integration**: EFS uses ECS task role for authentication
- **VPC Isolation**: EFS is only accessible within your VPC
- **Security Groups**: Network-level access control

---

## 💰 Cost Estimate

### EFS Pricing (us-east-1)
- **Storage**: $0.30/GB/month (Standard class)
- **Requests**: $0.01 per 1,000 requests
- **Data Transfer**: Free within same AZ

### Example Monthly Costs
| Storage Size | Estimated Cost |
|--------------|----------------|
| 1 GB | $0.30 |
| 10 GB | $3.00 |
| 100 GB | $30.00 |
| 500 GB | $150.00 |

---

## 📝 File Storage Flow

### Upload Process
```
User uploads image
    ↓
FastAPI receives file
    ↓
Saves to /app/user_data/files/{file_id}.{ext}
    ↓
EFS stores file persistently
    ↓
Returns URL: /api/file/{file_id}.{ext}
```

### Retrieval Process
```
User requests image: /api/file/{file_id}.{ext}
    ↓
FastAPI reads from /app/user_data/files/{file_id}.{ext}
    ↓
EFS returns file content
    ↓
Serves file to user
```

---

## 🔍 Troubleshooting

### Issue: Images not persisting after deployment
**Check:**
1. Verify EFS module is created: `terraform state list | grep efs`
2. Check ECS task definition has correct mount points
3. Verify USER_DATA_DIR env var is `/app/user_data`

### Issue: Permission denied errors
**Fix:**
1. Ensure ECS task role has permissions
2. Check EFS security groups allow ECS task access
3. Verify mount targets are in correct subnets

### Issue: Slow image loading
**Possible causes:**
1. EFS is network-based (expected slight latency)
2. Consider using EFS Provisioned Throughput for high traffic
3. Enable EFS Intelligent-Tiering to optimize costs

---

## 📚 Related Files

- `server/services/file_service.py` - File service implementation
- `server/routers/image_router.py` - Image upload endpoint
- `server/routers/file_router.py` - File serving endpoint
- `deployment/terraform/dev/main.tf` - DEV infrastructure
- `deployment/terraform/prod/main.tf` - PROD infrastructure

---

## ✅ Benefits of EFS Migration

1. **Persistence**: Images survive deployments and restarts
2. **Scalability**: Multiple ECS tasks can share the same files
3. **High Availability**: EFS is replicated across multiple AZs
4. **Managed**: AWS handles backups, patches, and scaling
5. **Security**: Built-in encryption and IAM integration

---

## 🎯 Next Steps

1. **Review Terraform changes** in this PR
2. **Apply to DEV** environment first
3. **Test thoroughly** - upload/retrieve images
4. **Monitor costs** in AWS Cost Explorer
5. **Apply to PROD** after DEV validation
6. **(Optional)** Set up lifecycle policies to auto-archive old images

---

*Last updated: October 17, 2025*

