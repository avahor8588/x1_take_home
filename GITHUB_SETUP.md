# GitHub Setup Instructions

## Step 1: Create GitHub Repository

1. Go to https://github.com/new
2. Repository name: `sandbox-control-plane` (or your preferred name)
3. Description: "Tiny sandbox platform for on-demand isolated runtimes"
4. Choose **Private** (or Public if you prefer)
5. **DO NOT** initialize with README, .gitignore, or license (we already have these)
6. Click "Create repository"

## Step 2: Push Your Code

After creating the repo, GitHub will show you commands. Use these:

```bash
cd /Users/aamilvahora/x1_take_home

# Add remote (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/sandbox-control-plane.git

# Or if using SSH:
# git remote add origin git@github.com:YOUR_USERNAME/sandbox-control-plane.git

# Push to GitHub
git branch -M main
git push -u origin main
```

## Step 3: Verify

Visit your GitHub repo URL to see all files uploaded.

## Alternative: Using GitHub CLI

If you have `gh` CLI installed:

```bash
cd /Users/aamilvahora/x1_take_home
gh repo create sandbox-control-plane --private --source=. --remote=origin --push
```

---

**Note:** Make sure you've committed all files first:
```bash
git status  # Check what's staged
git commit -m "Initial commit: Sandbox Control Plane Platform"
```

