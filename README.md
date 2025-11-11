# Creative Forge

**World's first open-source AI design agent** - A powerful multimodal generation platform with unlimited creative canvas, flexible deployment, and privacy-first design.

## 🚀 Features

### **Core Capabilities**
- **AI-Powered Design**: Generate images, videos, and designs using state-of-the-art AI models
- **Multi-Provider Support**: OpenAI, Google Gemini, Freepik Seedream, LiteLLM, Anthropic, and more
- **Real-time Collaboration**: WebSocket-based real-time updates and collaboration
- **Template System**: Create reusable AI-driven templates for repeated workflows
- **Infinite Canvas**: Unlimited creative canvas with Excalidraw integration
- **Asset Library**: Paginated gallery with "My Assets" view and image management

### **Advanced Features**
- **Streaming Responses**: Real-time streaming of AI responses and tool arguments
- **Multi-Model Testing**: Test and compare multiple AI models side-by-side
- **Image Editing**: Edit images using AI models (e.g., Google Gemini Nano Banana)
- **Template Marketplace**: Share and discover community templates
- **Modern UI Components**: Beautiful, responsive components with dark mode support
- **Extensible Architecture**: Plugin-based system for custom tools and models

## 🛠️ Tech Stack

### **Backend**
- **Framework**: FastAPI with Python 3.13+
- **Real-time**: WebSocket support for streaming responses
- **Storage**: Supabase Storage for image and asset management
- **Database**: Supabase PostgreSQL for templates and metadata
- **AI Orchestration**: LangGraph for agentic workflows

### **Frontend**
- **Framework**: React 19 with TypeScript
- **Styling**: Tailwind CSS with shadcn/ui components
- **Routing**: TanStack Router
- **State Management**: TanStack Query (React Query)
- **Canvas**: Excalidraw for infinite canvas
- **Animations**: Framer Motion for smooth animations
- **3D Graphics**: Three.js with React Three Fiber

### **AI Providers**
- **Text Models**: OpenAI GPT, Google Gemini, Anthropic Claude, LiteLLM
- **Image Generation**: DALL-E, Google Imagen, Freepik Seedream v4, Recraft
- **Video Generation**: OpenAI Sora 2, Google Veo, Runway Gen-3
- **Image Editing**: Google Gemini Nano Banana (2.5 Flash)

### **Development Tools**
- **Package Management**: Poetry (Python), npm (Node.js)
- **Build Tools**: Vite for frontend, uvicorn for backend
- **Automation**: Makefile for common tasks

## 📋 Prerequisites

- **Python 3.13+** (recommended: Homebrew Python 3.13)
- **Node.js 18+** and npm
- **Git**

## 🔑 Required API Keys

To use Creative Forge, you'll need API keys from the following services:

### **Essential Providers**
- **OpenAI**: For GPT models and DALL-E image generation
- **Google**: For Gemini models, Imagen/Veo generation, and image editing
- **Supabase**: For storage, authentication, and database (URL and anon key)

### **Recommended Providers**
- **Freepik**: For Seedream v4 image generation (high quality)
- **LiteLLM**: For additional model access and unified API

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
cp env.template .env

# Edit .env with your API keys
nano .env
```

**Required Environment Variables:**
- `VITE_SUPABASE_URL`: Your Supabase project URL
- `VITE_SUPABASE_ANON_KEY`: Your Supabase anonymous key
- `SUPABASE_SERVICE_ROLE_KEY`: Your Supabase service role key (for backend)
- `OPENAI_API_KEY`: Your OpenAI API key
- `GOOGLE_API_KEY`: Your Google API key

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
# Supabase Configuration (Required)
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_ANON_KEY=your_supabase_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key
SUPABASE_STORAGE_BUCKET=images

# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1

# Google Configuration
GOOGLE_API_KEY=your_google_api_key_here

# Freepik Configuration (Recommended for high-quality images)
FREEPIK_API_KEY=your_freepik_api_key_here

# LiteLLM Configuration (Optional)
LITELLM_API_KEY=your_litellm_api_key_here
LITELLM_BASE_URL=https://litellm.deriv.ai/v1

# Anthropic Configuration (Optional)
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Recraft Configuration (Optional)
RECRAFT_API_KEY=your_recraft_api_key_here

# Ollama Configuration (Optional - for local models)
OLLAMA_URL=http://localhost:11434

# Backend Configuration
BACKEND_PORT=57988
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
creative-forge-new/
├── server/                      # Backend Python code
│   ├── services/               # Business logic services
│   │   ├── langgraph_service/ # LangGraph agent orchestration
│   │   ├── storage_service.py # Supabase storage management
│   │   ├── config_service.py  # Configuration management
│   │   └── ...
│   ├── routers/               # API endpoints
│   │   ├── gallery_router.py  # Image gallery with pagination
│   │   ├── template_router.py # Template management
│   │   └── ...
│   ├── tools/                 # AI tools and integrations
│   │   ├── generate_image_by_*.py  # Image generation tools
│   │   └── ...
│   ├── prompts/               # Reusable prompt templates
│   └── main.py               # Server entry point
├── react/                     # Frontend React application
│   ├── src/
│   │   ├── routes/           # Page routes
│   │   │   ├── index.tsx     # Homepage with chatbox
│   │   │   ├── assets.tsx    # Asset library with pagination
│   │   │   ├── templates.tsx # Template marketplace
│   │   │   └── ...
│   │   ├── components/       # React components
│   │   │   ├── chat/         # Chat interface components
│   │   │   ├── material/     # Material/asset manager
│   │   │   ├── ui/           # UI components (shadcn)
│   │   │   └── ...
│   │   └── ...
│   └── vite.config.ts        # Vite configuration
├── .env                       # Environment variables (not in git)
├── env.template              # Environment template
├── Makefile                  # Development commands
└── README.md                 # This file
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
cd react && npm run build

# Start production backend
cd server && python3 main.py
```

### **Docker Deployment**
```bash
# Build Docker image
docker build -t creative-forge .

# Run container
docker-compose up -d
```

### **Supabase Setup**
1. Create a new Supabase project
2. Create a storage bucket named `images` (or update `SUPABASE_STORAGE_BUCKET`)
3. Enable RLS (Row Level Security) policies as needed
4. Copy your project URL and keys to `.env`

### **Environment-Specific Configuration**
- **Development**: Uses local file storage fallback
- **Production**: Uses Supabase Storage with CDN URLs
- **Environment variables take precedence** over config files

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

### **Documentation**
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [React Documentation](https://react.dev/)
- [TanStack Router](https://tanstack.com/router)
- [Supabase Documentation](https://supabase.com/docs)

### **AI Provider APIs**
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)
- [Google AI Studio](https://aistudio.google.com/)
- [Freepik API Documentation](https://developers.freepik.com/)
- [Anthropic API Reference](https://docs.anthropic.com/)

### **UI Components**
- [shadcn/ui Components](https://ui.shadcn.com/)
- [Tailwind CSS](https://tailwindcss.com/)
- [Framer Motion](https://www.framer.com/motion/)
- [Excalidraw](https://excalidraw.com/)

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🎯 Key Features Explained

### **Template System**
Create reusable AI-driven templates that standardize your workflows:
- Define prompts with `{{prompt}}` placeholders
- Select specific AI models for each template
- Share templates with your team or the community
- Browse featured and public templates

### **Asset Library**
Manage your generated images with a powerful gallery:
- **Pagination**: Load images in batches (20 per page)
- **My Assets**: Default view showing your generated images
- **Search & Filter**: Find images quickly
- **Metadata**: View model information and prompts
- **Add to Chat**: Use images as context for editing

### **Infinite Canvas**
Create complex designs with Excalidraw integration:
- Unlimited canvas space
- Multiple images side-by-side
- Real-time collaboration
- Export and share designs

### **Streaming Responses**
Experience real-time AI interactions:
- See tool arguments stream in as they're generated
- Watch prompts and aspect ratios appear live
- Get immediate feedback on image generation progress

## 🙏 Acknowledgments

- OpenAI for GPT and DALL-E models
- Google for Gemini, Imagen, Veo, and Nano Banana models
- Freepik for Seedream v4 image generation
- Anthropic for Claude models
- Supabase for storage and database infrastructure
- The open-source community for amazing tools and libraries

---

**Happy creating! 🎨✨**

*Creative Forge - Your intelligent creative partner*










