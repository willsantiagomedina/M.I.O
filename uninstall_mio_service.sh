#!/bin/bash

# M.I.O. Background Service Uninstaller

set -e

echo "🛑 M.I.O. Background Service Uninstaller"
echo "======================================="

# Define paths
PLIST_FILE="com.willsantiago.mio.plist"
LAUNCHAGENTS_DIR="$HOME/Library/LaunchAgents"

# Stop the service
echo "⏹️  Stopping M.I.O. service..."
launchctl stop com.willsantiago.mio 2>/dev/null || echo "   Service was not running"

# Unload the service
echo "📤 Unloading M.I.O. service..."
launchctl unload "$LAUNCHAGENTS_DIR/$PLIST_FILE" 2>/dev/null || echo "   Service was not loaded"

# Remove the plist file
echo "🗑️  Removing LaunchAgent..."
rm -f "$LAUNCHAGENTS_DIR/$PLIST_FILE"

echo ""
echo "✅ M.I.O. Background Service Uninstalled!"
echo ""
echo "📝 Note: Log files and the M.I.O. application remain in:"
echo "   /Users/willsantiago/Documents/Mio/"
echo ""
echo "🔄 To reinstall, run: ./install_mio_service.sh"
