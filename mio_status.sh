#!/bin/bash

# M.I.O. Background Service Status Checker

echo "📊 M.I.O. Background Service Status"
echo "=================================="

# Check if service is loaded
echo "🔍 Checking service status..."
if launchctl list | grep -q "com.willsantiago.mio"; then
    echo "✅ M.I.O. service is loaded"
    
    # Get detailed status
    echo ""
    echo "📋 Service Details:"
    launchctl list com.willsantiago.mio
    
else
    echo "❌ M.I.O. service is not loaded"
    echo "   Run ./install_mio_service.sh to install"
fi

echo ""
echo "📂 Recent log entries:"
echo "======================"
MIO_LOG="/Users/willsantiago/Documents/Mio/logs/mio_daemon.log"
if [ -f "$MIO_LOG" ]; then
    tail -10 "$MIO_LOG"
else
    echo "❌ Log file not found: $MIO_LOG"
fi

echo ""
echo "🔧 Management Commands:"
echo "   View live logs: tail -f /Users/willsantiago/Documents/Mio/logs/mio_daemon.log"
echo "   Restart service: launchctl kickstart -k gui/$(id -u)/com.willsantiago.mio"
echo "   Stop service: launchctl stop com.willsantiago.mio"
echo "   Start service: launchctl start com.willsantiago.mio"
