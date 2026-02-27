# Coaching Institute Management System

## Overview
A complete Flask-based web application for managing a coaching institute. Features course management, student enrollment, exam systems, announcements, and payment integration.

## Project Architecture

### Technology Stack
- **Backend**: Python Flask 3.x
- **Database**: SQLite with SQLAlchemy ORM
- **Authentication**: Session-based with password hashing (Werkzeug)
- **Frontend**: HTML5, CSS3, JavaScript with Jinja2 templates

### Key Features
1. **User Management**: Student and admin accounts with role-based access
2. **Course Management**: Create, edit, and manage courses with pricing
3. **Enrollment System**: Student enrollment with payment tracking
4. **Exam System**: Create and manage exams with submissions
5. **Announcements**: Admin announcements for students
6. **Payment Integration**: Razorpay integration for fee collection

### File Structure
```
.
├── app.py                  # Main Flask application (all backend code)
├── requirements.txt        # Python dependencies
├── templates/              # Jinja2 templates
│   ├── index.html          # Homepage
│   ├── login.html          # Login page
│   ├── register.html       # Registration page
│   ├── courses.html        # Course listing
│   ├── course-detail.html  # Individual course details
│   ├── exams.html          # Exam system
│   ├── profile.html        # User profile
│   ├── profile-settings.html # Profile settings
│   ├── announcements.html  # Announcements page
│   ├── blogs.html          # Blog posts
│   ├── admin/              # Admin panel templates
│   └── student/            # Student-specific templates
└── static/uploads/         # User uploaded files
```

## Default Credentials
- **Admin Email**: admin@excellenceacademy.com
- **Admin Password**: admin123

## Running the Project
The Flask app runs on port 5000. Access via the webview URL.

## Recent Changes
- **February 03, 2026**: Fixed student exam access issue
  - Students can now attend online exams created by admin
  - Fixed `is_available()` method - previously checked strict start/end times causing timezone issues
  - Now exams are available if: active=True AND end_time has not passed
- **January 22, 2026**: Mobile navigation and hero video fixes
  - **Consistent mobile navigation**: Added mobile hamburger menu to all pages (courses, course-detail, announcements, exams, profile, profile-settings)
  - Mobile menu includes: sliding sidebar from right, overlay backdrop, nav links with icons, user info/logout for logged-in users
  - Fixed all nav link URLs to use correct paths (/about, /contact, /profile)
  - **Hero video on mobile**: Changed to object-fit: contain to show full video without cropping
  - Hero banner now uses position: relative without clip-path on mobile for better tagline visibility
- **January 22, 2026**: Mobile responsiveness and course detail page redesign
  - **Index.html mobile responsive**: Added comprehensive breakpoints at 768px and 480px for all sections (hero, testimonial, programs, research, stats, footer, ticker)
  - **Course-detail.html redesigned**: Modern curriculum grid layout with compact subject cards, numbered modules, gradient active states, colored content icons (video=red, pdf=blue, text=green)
  - Fixed Jinja template expression for calculating total lessons using namespace pattern
  - Lock icons display for non-enrolled users on course content
- **January 22, 2026**: Changed course creation and editing from popup modals to dedicated pages
  - New route `/admin/courses/create` with multi-step form inline on the page
  - New route `/admin/courses/<id>/edit` with dedicated edit page that pre-populates course data
  - "Create New Course" and "Edit" buttons now link to dedicated pages instead of modals
  - Multi-step wizard (5 steps) displayed directly on page for better UX
  - Fixed duplicate subjects bug: edit page now deletes all subjects before recreating
  - Progress persistence verified: student progress saves to database via `/api/progress` endpoint
  - Responsive design: course-learning page has mobile breakpoints at 968px and 480px

## Development Notes
- Database is SQLite, auto-initialized on first run
- Debug mode enabled for development
- All routes and models contained in single app.py file
