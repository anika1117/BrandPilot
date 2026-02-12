# 🛩️ BrandPilot - AI Branding Co-Founder

**BrandPilot** is an intelligent AI-powered branding platform that guides startups and entrepreneurs through a comprehensive 8-stage journey to build their complete brand identity from scratch.

---

## 🤖 AI Models Used

### 1. **Groq (LLaMA 3.3 70B Versatile)**
- **Purpose**: Primary language model for all text generation tasks
- **Model**: `llama-3.3-70b-versatile`
- **Use Cases**:
  - Brand name generation
  - Tagline creation
  - Mission & vision statements
  - Brand story development
  - Investor pitch creation
  - Customer persona analysis
  - Social media content
  - Email campaign drafts
  - Content planning
  - Review sentiment analysis
  - Brand consistency checking
  - Strategic consulting (BuzzAI)

### 2. **Stability AI (Stable Diffusion XL)**
- **Purpose**: Image generation for visual branding
- **Model**: `stable-diffusion-xl-1024-v1-0`
- **Use Cases**:
  - Logo design generation
  - Visual concept creation
  - Brand imagery

---

## 📋 Complete Workflow

### **Stage 1: Foundation** 🏗️
**Objective**: Define the core DNA of your brand

**Inputs Required**:
- Industry/Niche (e.g., SaaS, Fintech, Health)
- Target Audience (e.g., millennial freelancers)
- Brand Tone (Modern, Bold, Professional, Friendly, Luxury)
- Unique Value Proposition
- Core Offering description

**Outputs**: Structured brand DNA foundation

---

### **Stage 2: Identity** 🆔
**Objective**: Create your brand's name, voice, and purpose

#### Sub-Stage 2.1: Brand Name
- **AI generates**: 9 unique brand name options with explanations
- **User selects**: One brand name from the grid
- **Output**: Selected brand name

#### Sub-Stage 2.2: Tagline
- **AI generates**: 5 tagline variations
- **User selects**: One tagline
- **Output**: Brand tagline

#### Sub-Stage 2.3: Mission & Vision
- **AI generates**: 3 mission-vision statement pairs
- **User selects**: One pair
- **Output**: Mission and vision statements

---

### **Stage 3: Visual** 🎨
**Objective**: Define your brand's aesthetic identity

#### Sub-Stage 3.1: Color Palette
- **AI generates**: 3 distinct color palette options with hex codes
- **User selects**: One palette
- **Output**: Brand color scheme (hex codes)

#### Sub-Stage 3.2: Logo
- **AI generates**: 3 logo design concept prompts
- **User selects**: One concept
- **AI generates**: Logo image using Stability AI
- **Output**: Downloadable logo (PNG)

---

### **Stage 4: Strategy** ♟️
**Objective**: Position your brand for success

#### Sub-Stage 4.1: Brand Story
- **AI generates**: 3 brand story concepts (short, medium, long versions)
- **User selects**: One story concept
- **Output**: Brand narrative

#### Sub-Stage 4.2: Investor Pitch
- **AI generates**: 3 elevator pitch variations (75-100 words each)
- **User selects**: One pitch angle
- **Output**: Investor-ready pitch

#### Sub-Stage 4.3: Customer Persona
- **AI generates**: 3 detailed customer personas
- **User selects**: Primary persona
- **Output**: Target customer profile

---

### **Stage 5: Marketing** 📢
**Objective**: Prepare go-to-market messaging

#### Sub-Stage 5.1: Social Media Content
- **User inputs**: Post topic
- **AI generates**: 3 platform-specific posts (Instagram, Twitter/X, LinkedIn)
- **User selects**: Platform to view content
- **Output**: Ready-to-post social media content

#### Sub-Stage 5.2: Email Campaigns
- **User inputs**: Email purpose (e.g., Welcome Series)
- **AI generates**: 3 email variations with subject lines and body
- **User selects**: Email draft
- **Output**: Email campaign template

#### Sub-Stage 5.3: Content Plan
- **AI generates**: 3 distinct 7-day content calendar strategies
- **User selects**: Content strategy
- **Output**: Week-long content roadmap

---

### **Stage 6: Optimize** ⚡
**Objective**: Refine and improve brand messaging

#### Sub-Stage 6.1: Review Analyzer
- **User inputs**: Customer review text
- **AI analyzes**: Sentiment and suggests professional response
- **Output**: Sentiment analysis + response suggestion

#### Sub-Stage 6.2: Summarizer
- **User inputs**: Long-form text
- **AI generates**: Executive summary
- **Output**: Concise summary

#### Sub-Stage 6.3: Brand Consistency
- **User inputs**: Content to check
- **AI evaluates**: Alignment with brand tone and voice
- **Output**: Consistency critique and suggestions

---

### **Stage 7: BuzzAI** 🤖
**Objective**: Strategic growth consulting

**Features**:
- Interactive AI chat consultant
- Context-aware of your complete brand DNA
- Provides strategic advice on:
  - Pricing strategy
  - Market positioning
  - Growth roadmap
  - Differentiation tactics
  - Monetization strategies

**Output**: Conversational strategic guidance

---

### **Stage 8: Brand Kit** 📦
**Objective**: Export your complete brand identity

**Includes**:
- Brand name & tagline
- Industry & audience
- Brand tone
- Mission & vision statements
- Color palette (hex codes)
- All generated assets

**Export Formats**:
- JSON (structured data)
- TXT (human-readable)
- PDF (professional document)

---

## 🔐 User Features

### Authentication
- Secure user registration with bcrypt password hashing
- Login/logout functionality
- User-specific data persistence

### History System
- Clean, timeline-based generation history
- Organized by feature/section
- Timestamp tracking
- Preview + full content view
- Individual entry deletion
- Bulk history clearing

### Profile Management
- Usage statistics
- Password updates
- Account management

---

## 🛠️ Technical Stack

### Backend
- **Framework**: Streamlit
- **Language**: Python 3.x
- **Authentication**: bcrypt
- **Data Storage**: JSON-based user database

### AI APIs
- **Groq API**: Text generation (LLaMA 3.3 70B)
- **Stability AI API**: Image generation (SDXL)
- **OpenRouter API**: (Configured, available for future use)

### Libraries
- `streamlit` - Web framework
- `groq` - Groq API client
- `python-dotenv` - Environment variable management
- `bcrypt` - Password hashing
- `requests` - HTTP client for API calls
- `Pillow` - Image processing
- `fpdf` - PDF generation

---

## 🚀 Installation & Setup

### Prerequisites
- Python 3.8+
- API Keys:
  - Groq API Key
  - Stability AI API Key
  - OpenRouter API Key (optional)

### Installation Steps

1. **Clone the repository**
```bash
git clone https://github.com/anika1117/BrandPilot.git
cd BrandPilot
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure environment variables**

Create a `.env` file in the project root:
```env
GROQ_API_KEY=your_groq_api_key_here
STABILITY_API_KEY=your_stability_api_key_here
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

4. **Run the application**
```bash
streamlit run app.py
```

5. **Access the app**
- Open your browser to `http://localhost:8501`
- Create an account or login
- Start your branding journey!

---

## 📁 Project Structure

```
BrandPilot/
├── app.py                 # Main application file
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (API keys)
├── users.json            # User database (auto-generated)
├── README.md             # This file
└── .gitignore            # Git ignore rules
```

---

## 🎨 Design Philosophy

### Premium UI/UX
- Dark mode aesthetic with glassmorphism effects
- Smooth transitions and micro-animations
- Responsive card-based layouts
- Intuitive stage-based navigation
- Clean, professional typography (Inter font family)

### User Experience
- **Linear Progression**: Guided 8-stage journey
- **Flexibility**: Jump between completed stages
- **Choice-Driven**: Multiple AI-generated options at each step
- **Persistent**: All data saved to user account
- **Exportable**: Download complete brand kit

---

## 🔒 Security

- Passwords hashed using bcrypt
- API keys stored in environment variables
- User data isolated per account
- No sensitive data in version control

---

## 📊 Data Flow

1. **User Input** → Brand DNA parameters
2. **AI Processing** → Groq generates text content
3. **User Selection** → Choose preferred options
4. **State Management** → Session state + JSON database
5. **History Logging** → Clean, formatted entries
6. **Export** → JSON/TXT/PDF brand kit

---

## 🌟 Key Features

✅ **8-Stage Guided Journey**: From foundation to final brand kit  
✅ **AI-Powered Generation**: Intelligent content creation  
✅ **Multiple Options**: 3-9 variations for every element  
✅ **Visual Identity**: Logo generation with Stable Diffusion  
✅ **Strategic Consulting**: BuzzAI chat advisor  
✅ **Complete Export**: Download full brand kit  
✅ **User Accounts**: Secure authentication & history  
✅ **Clean History**: Human-readable timeline  
✅ **Premium Design**: Modern, professional UI  

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---

## 📄 License

This project is open source and available under the MIT License.

---

## 👤 Author

**Anika**
- GitHub: [@anika1117](https://github.com/anika1117)

---

## 🙏 Acknowledgments

- **Groq** for lightning-fast LLM inference
- **Stability AI** for image generation capabilities
- **Streamlit** for the amazing web framework

---

**Built with ❤️ for entrepreneurs and startups worldwide**
