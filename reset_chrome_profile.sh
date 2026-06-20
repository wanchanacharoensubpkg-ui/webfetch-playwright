#!/bin/bash
# สคริปต์สำหรับลบ Chrome Profile และ Cookies เพื่อเริ่มต้นใหม่
# ใช้เมื่อติด Cloudflare challenge นานเกินไป

echo "🗑️  Resetting Chrome Profile และ Cloudflare Cookies..."

# ลบ Chrome Profile  
if [ -d "chrome_profile" ]; then
    echo "   - ลบ chrome_profile directory..."
    rm -rf chrome_profile/
    echo "   ✓ ลบ chrome_profile สำเร็จ"
else
    echo "   - chrome_profile ไม่มีอยู่"
fi

# ลบ Cloudflare clearance cookies
if [ -f "cf_clearance_cookies.json" ]; then
    echo "   - ลบ cf_clearance_cookies.json..."
    rm -f cf_clearance_cookies.json
    echo "   ✓ ลบ cookies สำเร็จ"
else
    echo "   - cf_clearance_cookies.json ไม่มีอยู่"
fi

# ลบ temporary cookies
if [ -f ".cookies.txt" ]; then
    echo "   - ลบ .cookies.txt..."
    rm -f .cookies.txt
    echo "   ✓ ลบ temporary cookies สำเร็จ"
fi

echo ""
echo "✅ Reset เสร็จสมบูรณ์!"
echo "📝 ตอนนี้สามารถรัน main1.py ใหม่ได้"
echo ""
echo "   ./venv/bin/python3 main1.py"
echo ""
