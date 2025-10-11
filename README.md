# Creative Forge

AI design agent web application for creating stunning visuals, videos, and designs.

## 🚀 Features

- **AI-Powered Design**: Generate images, videos, and designs using state-of-the-art AI models
- **Multi-Provider Support**: OpenAI, Google, LiteLLM, Anthropic, and more
- **Real-time Collaboration**: WebSocket-based real-time updates and collaboration
- **Modern Web Interface**: React-based frontend with responsive design
- **Extensible Architecture**: Plugin-based system for custom tools and models

## 🛠️ Tech Stack

- **Backend**: FastAPI, Python 3.13+, WebSocket support
- **Frontend**: React 19, TypeScript, Tailwind CSS
- **AI Providers**: OpenAI, Google Gemini, LiteLLM, Anthropic Claude
- **Image Generation**: DALL-E, Imagen, Recraft
- **Video Generation**: OpenAI Sora 2, Google Veo, Runway
- **Development**: Poetry, Makefile automation

## 📋 Prerequisites

- **Python 3.13+** (recommended: Homebrew Python 3.13)
- **Node.js 18+** and npm
- **Git**

## 🔑 Required API Keys

To use Creative Forge, you'll need API keys from the following services:

### **Essential Providers**
- **OpenAI**: For GPT models and DALL-E image generation
- **Google**: For Gemini models and Imagen/Veo generation
- **LiteLLM**: For additional model access (optional)

### **Optional Providers**
- **Anthropic**: For Claude models
- **Recraft**: For additional image generation
- **Ollama**: For local model inference

## 🚀 Quick Start

### **1. Clone the Repository**
```bash
git clone <your-repo-url>
cd creative_forge
```

### **2. Setup Environment**
```bash
# Copy environment template
cp .env.example .env

# Edit .env with your API keys
nano .env
```

### **3. Install Dependencies**
```bash
# Backend dependencies
make setup-dev

# Frontend dependencies
make frontend-install
```

### **4. Start Development Servers**
```bash
# Start both frontend and backend
make dev

# Or start individually
make run          # Backend only
make frontend-dev # Frontend only
```

### **5. Access the Application**
- **Frontend**: http://localhost:5174
- **Backend API**: http://localhost:57988

## ⚙️ Configuration

### **Environment Variables (.env)**
Create a `.env` file in the project root:

```bash
# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1

# Google Configuration
GOOGLE_API_KEY=your_google_api_key_here

# LiteLLM Configuration
LITELLM_API_KEY=your_litellm_api_key_here
LITELLM_BASE_URL=https://litellm.deriv.ai/v1

# Anthropic Configuration

# Discord Midjourney Configuration
# Configure Discord Midjourney settings in config.toml file
# Edit server/user_data/config.toml and set:
# [discord_midjourney]
# bot_token = "your_discord_bot_token_here"
# application_id = "your_discord_application_id_here"
# channel_id = "your_discord_channel_id_here"
# guild_id = "your_discord_guild_id_here"
# is_custom = true

# Recraft Configuration
RECRAFT_API_KEY=your_recraft_api_key_here

# Freepik Configuration
FREEPIK_API_KEY=your_freepik_api_key_here

# ComfyUI Configuration
COMFYUI_URL=http://127.0.0.1:8188
COMFYUI_API_KEY=your_comfyui_api_key_here

# Ollama Configuration
OLLAMA_URL=http://localhost:11434
OLLAMA_API_KEY=your_ollama_api_key_hereANTHROPIC_API_KEY=your_anthropic_api_key_here

# Recraft Configuration
RECRAFT_API_KEY=your_recraft_api_key_here

# Custom Configuration
CUSTOM_IMAGE_API_URL=https://your-api-endpoint.com
CUSTOM_IMAGE_API_KEY=your_custom_api_key_here
```

### **Configuration File (config.toml)**
The application will automatically generate `server/user_data/config.toml` from your environment variables, or you can create it manually using `config_example.toml` as a template.

## 🔧 Development Commands

### **Makefile Commands**
```bash
make help              # Show all available commands
make setup-dev         # Setup development environment
make dev               # Start both servers
make run               # Start backend only
make frontend-dev      # Start frontend only
make test              # Run tests
make format            # Format code
make lint              # Run linting
make clean             # Clean up generated files
```

### **Backend Development**
```bash
cd server
python3 main.py                    # Run server
python3 -m uvicorn main:app --reload  # Development mode
```

### **Frontend Development**
```bash
cd react
npm run dev          # Start development server
npm run build        # Build for production
npm run test         # Run tests
```

## 📁 Project Structure

```
creative_forge/
├── server/                 # Backend Python code
│   ├── user_data/         # User data and configuration
│   │   ├── config.toml    # Main configuration file
│   │   └── settings.json  # User settings
│   ├── services/          # Business logic services
│   ├── routers/           # API endpoints
│   ├── tools/             # AI tools and integrations
│   └── main.py           # Server entry point
├── react/                 # Frontend React application
│   ├── src/              # Source code
│   ├── components/       # React components
│   └── vite.config.ts    # Vite configuration
├── .env                  # Environment variables (not in git)
├── .env.example          # Environment template
├── config_example.toml   # Configuration template
├── Makefile              # Development commands
└── README.md             # This file
```

## 🔐 Security & Best Practices

### **API Key Management**
- **Never commit API keys** to version control
- **Use environment variables** for sensitive data
- **Rotate API keys** regularly
- **Use least privilege** API keys when possible

### **Environment Setup**
- **Development**: Use `.env` file with local API keys
- **Production**: Use environment variables or secure secret management
- **Testing**: Use mock API keys or test accounts

## 🧪 Testing

```bash
# Run all tests
make test

# Run specific test suites
cd server && python3 -m pytest tests/
cd react && npm test

# Run with coverage
make test-coverage
```

## 🚀 Deployment

### **Production Build**
```bash
# Build frontend
make build-frontend

# Start production backend
make run-prod
```

### **Docker Deployment**
```bash
# Build Docker image
make docker-build

# Run container
make docker-run
```

## 🤝 Contributing

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Set up development environment**: `make setup-dev`
4. **Make your changes**
5. **Run tests**: `make test`
6. **Format code**: `make format`
7. **Commit changes**: `git commit -m 'Add amazing feature'`
8. **Push to branch**: `git push origin feature/amazing-feature`
9. **Open a Pull Request**

### **Development Guidelines**
- Follow the existing code style
- Add tests for new features
- Update documentation as needed
- Use conventional commit messages

## 🐛 Troubleshooting

### **Common Issues**

#### **Backend Won't Start**
```bash
# Check Python version
python3 --version  # Should be 3.13+

# Check dependencies
make setup-dev

# Check configuration
ls -la server/user_data/config.toml
```

#### **Frontend Can't Connect to Backend**
```bash
# Check if backend is running
lsof -i :57988

# Check proxy configuration
cat react/vite.config.ts
```

#### **API Key Issues**
```bash
# Verify environment variables
cat .env

# Check configuration file
cat server/user_data/config.toml
```

### **Logs and Debugging**
```bash
# Backend logs
make logs

# Check running processes
make env-check
```

## 📚 Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [React Documentation](https://react.dev/)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)
- [Google AI Studio](https://aistudio.google.com/)

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OpenAI for GPT and DALL-E models
- Google for Gemini, Imagen, and Veo models
- Anthropic for Claude models
- The open-source community for amazing tools and libraries

---

**Happy creating! 🎨✨**










