# WardrobeOS

WardrobeOS is an offline-first desktop wardrobe management application built with Python and PySide6. It helps users organize clothing, build outfits, track wear history, manage laundry, and visualize wardrobe statistics through a clean and responsive interface.

The application stores all wardrobe information locally using SQLite and performs image processing to generate transparent clothing assets for outfit composition.

---

## Features

- Clothing inventory management
- Category-based wardrobe organization
- Background removal and thumbnail generation
- Favorites
- Compatibility management
- Laundry tracking
- Today's Outfit logging
- Wear count tracking
- Manual and assisted outfit builder
- Wardrobe statistics
- Theme support
- Local backup and restore

---

## Technology Stack

- Python
- PySide6
- SQLite
- Pillow
- remove.bg API
- Qt Style Sheets (QSS)

---

# Home

![Home](README_assets/home.gif)

The home screen provides quick access to every major feature of the application.

---

# Categories

![Categories](README_assets/categories.gif)

Browse clothing by category using a clean visual grid.

Each clothing item can be opened to view complete details.

---

# Adding Clothing

![Add Clothing](README_assets/add_clothing.gif)

Add clothing items with metadata including:

- Name
- Brand
- Color
- Size
- Purchase Date
- Price
- Notes

Images are automatically processed to remove backgrounds and generate thumbnails.

---

# Clothing Details

![Clothing Detail](README_assets/clothing_detail.gif)

View complete information about a clothing item.

Supported actions include:

- Edit
- Delete
- Favorite
- Laundry
- Compatibility management

---

# Favorites

![Favorites](README_assets/favorites.gif)

Quickly access all favorited clothing items.

Favorites update instantly throughout the application.

---

# Compatibility

![Compatibility](README_assets/compatibility.gif)

Create manual compatibility relationships between clothing items.

Compatibility is bidirectional and powers the assisted outfit builder.

---

# Laundry

![Laundry](README_assets/laundry.gif)

Track clothing currently in the laundry and mark items as clean when finished.

---

# Today's Outfit

![Today's Outfit](README_assets/todays_outfit.gif)

Log the outfit worn each day.

Wear counts are updated automatically and editing an outfit correctly adjusts historical wear counts.

---

# Outfit Builder

![Manual Outfit Builder](README_assets/outfit_builder.gif)

![Automated Outfit Builder](README_assets/outfit_builder2.gif)

Create outfits using transparent clothing images.

Supports:

- Manual outfit creation
- Compatibility-assisted outfit generation
- Outfit export as PNG

---

# Statistics

![Statistics](README_assets/statistics.gif)

Visualize wardrobe usage including wear counts, category distribution, favorites, and other wardrobe insights.

---

# Settings

![Settings](README_assets/settings.gif)

Manage application preferences, theme selection, and local backup and restore.

---

# Installation

Clone the repository:

```bash
git clone https://github.com/sragvideadalready/wardrobe-app.git
cd WardrobeOS
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
python main.py
```

---

# Project Structure

```
WardrobeOS/
│
├── app/
├── assets/
├── config/
├── database/
├── dialogs/
├── models/
├── pages/
├── repositories/
├── services/
├── tests/
├── theme/
├── widgets/
│
├── main.py
├── requirements.txt
└── README.md
```

---

# License

This project is intended for educational and portfolio purposes.