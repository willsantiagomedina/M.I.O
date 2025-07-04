#!/bin/bash

# M.I.O. Background Service Installer
# This script sets up M.I.O. to run automatically like Siri

set -e

echo "🚀 M.I.O. Background Service Installer"
echo "====================================="

# Define paths
MIO_DIR="/Users/willsantiago/Documents/Mio"
PLIST_FILE="com.willsantiago.mio.plist"
LAUNCHAGENTS_DIR="$HOME/Library/LaunchAgents"
DAEMON_SCRIPT="mio_daemon.py"

# Create logs directory
echo "📁 Creating logs directory..."
mkdir -p "$MIO_DIR/logs"

# Make daemon executable
echo "🔧 Making daemon executable..."
chmod +x "$MIO_DIR/$DAEMON_SCRIPT"

# Copy plist to LaunchAgents directory
echo "📋 Installing LaunchAgent..."
mkdir -p "$LAUNCHAGENTS_DIR"
cp "$MIO_DIR/$PLIST_FILE" "$LAUNCHAGENTS_DIR/$PLIST_FILE"

# Load the service
echo "⚡ Loading M.I.O. service..."
launchctl load "$LAUNCHAGENTS_DIR/$PLIST_FILE"

# Start the service
echo "🎯 Starting M.I.O. service..."
launchctl start com.willsantiago.mio

echo ""
echo "✅ M.I.O. Background Service Installation Complete!"
echo ""
echo "🎉 M.I.O. is now running as a background service!"
echo "   - It will start automatically when you log in"
echo "   - It will restart automatically if it crashes"
echo "   - Just say 'mio' or 'wakey wakey' anytime!"
echo ""
echo "📊 Service Management Commands:"
echo "   Check status: launchctl list | grep mio"
echo "   Stop service: launchctl stop com.willsantiago.mio"
echo "   Start service: launchctl start com.willsantiago.mio"
echo "   Restart service: launchctl kickstart -k gui/$(id -u)/com.willsantiago.mio"
echo "   View logs: tail -f $MIO_DIR/logs/mio_daemon.log"
echo ""
echo "🔧 To uninstall, run: ./uninstall_mio_service.sh"
