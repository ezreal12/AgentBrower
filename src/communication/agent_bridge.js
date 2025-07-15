// AgentBrowser - Enhanced JavaScript Bridge with Comprehensive Logging
console.log('🔗 === JavaScript Bridge Initialization Started ===');
console.log('🔗 Browser:', navigator.userAgent);
console.log('🔗 Location:', window.location.href);
console.log('🔗 Document ready state:', document.readyState);

window.AgentBridge = {
    connected: false,
    pythonBridge: null,
    retryCount: 0,
    maxRetries: 15,
    channel: null,
    
    init: function() {
        console.log('🔗 === AgentBridge.init() called ===');
        console.log('🔗 Attempt:', this.retryCount + 1, '/', this.maxRetries);
        console.log('🔗 Current state - connected:', this.connected, 'pythonBridge:', !!this.pythonBridge);
        
        // Step 1: Check qt object availability
        console.log('🔗 Step 1: Checking qt object availability...');
        if (typeof qt === 'undefined') {
            console.warn('🔗 ❌ qt object not available');
            console.log('🔗 Available globals:', Object.keys(window).filter(k => k.startsWith('q') || k.includes('qt')));
            this.retryCount++;
            if (this.retryCount < this.maxRetries) {
                console.log('🔗 ⏰ Retrying in 500ms...');
                setTimeout(() => this.init(), 500);
            } else {
                console.error('🔗 ❌ FATAL: Failed to find qt object after', this.maxRetries, 'attempts');
            }
            return;
        }
        console.log('🔗 ✅ qt object found:', qt);
        console.log('🔗 qt properties:', Object.keys(qt));
        
        // Step 2: Check webChannelTransport availability
        console.log('🔗 Step 2: Checking webChannelTransport availability...');
        if (typeof qt.webChannelTransport === 'undefined') {
            console.warn('🔗 ❌ qt.webChannelTransport not available');
            console.log('🔗 qt object contents:', qt);
            this.retryCount++;
            if (this.retryCount < this.maxRetries) {
                console.log('🔗 ⏰ Retrying in 500ms...');
                setTimeout(() => this.init(), 500);
            } else {
                console.error('🔗 ❌ FATAL: Failed to find webChannelTransport after', this.maxRetries, 'attempts');
            }
            return;
        }
        console.log('🔗 ✅ webChannelTransport found:', qt.webChannelTransport);
        
        // Step 3: Check QWebChannel availability
        console.log('🔗 Step 3: Checking QWebChannel availability...');
        if (typeof QWebChannel === 'undefined') {
            console.error('🔗 ❌ QWebChannel not defined - qwebchannel.js may not be loaded');
            console.log('🔗 Available globals:', Object.keys(window).filter(k => k.includes('Web') || k.includes('Channel')));
            this.retryCount++;
            if (this.retryCount < this.maxRetries) {
                console.log('🔗 ⏰ Retrying in 1000ms...');
                setTimeout(() => this.init(), 1000);
            } else {
                console.error('🔗 ❌ FATAL: QWebChannel not available after', this.maxRetries, 'attempts');
            }
            return;
        }
        console.log('🔗 ✅ QWebChannel found:', QWebChannel);
        
        // Step 4: Create QWebChannel
        console.log('🔗 Step 4: Creating QWebChannel instance...');
        try {
            new QWebChannel(qt.webChannelTransport, (channel) => {
                console.log('🔗 ✅ QWebChannel created successfully!');
                console.log('🔗 Channel object:', channel);
                console.log('🔗 Channel properties:', Object.keys(channel));
                
                this.channel = channel;
                
                // Step 5: Check available objects
                console.log('🔗 Step 5: Checking available objects...');
                console.log('🔗 channel.objects:', channel.objects);
                console.log('🔗 Available object names:', Object.keys(channel.objects));
                console.log('🔗 Available object count:', Object.keys(channel.objects).length);
                
                // Step 6: Get Python bridge
                console.log('🔗 Step 6: Getting Python bridge object...');
                if (channel.objects.pythonBridge) {
                    this.pythonBridge = channel.objects.pythonBridge;
                    console.log('🔗 ✅ Python bridge found:', this.pythonBridge);
                    console.log('🔗 Python bridge methods:', Object.keys(this.pythonBridge));
                    
                    // Step 7: Test connection
                    console.log('🔗 Step 7: Testing connection...');
                    this.pythonBridge.test_connection("JavaScript bridge test", (result) => {
                        console.log('🔗 ✅ Connection test result:', result);
                        this.connected = true;
                        console.log('🔗 🎉 Bridge initialization complete!');
                    });
                } else {
                    console.error('🔗 ❌ pythonBridge not found in channel.objects');
                    console.log('🔗 Available objects:', Object.keys(channel.objects));
                }
            });
        } catch (error) {
            console.error('🔗 ❌ Error creating QWebChannel:', error);
            this.retryCount++;
            if (this.retryCount < this.maxRetries) {
                console.log('🔗 ⏰ Retrying in 2000ms...');
                setTimeout(() => this.init(), 2000);
            } else {
                console.error('🔗 ❌ FATAL: Failed to create QWebChannel after', this.maxRetries, 'attempts');
            }
        }
    },
    
    sendMessage: function(messageType, data) {
        console.log('🔗 === sendMessage called ===');
        console.log('🔗 Type:', messageType);
        console.log('🔗 Data:', data);
        
        if (!this.connected || !this.pythonBridge) {
            console.error('🔗 ❌ Bridge not connected or pythonBridge not available');
            console.log('🔗 Connection state - connected:', this.connected, 'bridge:', !!this.pythonBridge);
            return;
        }
        
        try {
            const dataString = typeof data === 'string' ? data : JSON.stringify(data);
            console.log('🔗 Sending to Python bridge...');
            
            this.pythonBridge.receive_message(messageType, dataString, (result) => {
                console.log('🔗 ✅ Response from Python:', result);
            });
        } catch (error) {
            console.error('🔗 ❌ Error sending message:', error);
            console.log('🔗 Connection state - connected:', this.connected, 'bridge:', !!this.pythonBridge);
        }
    },
    
    // 🔥 FIX: Add sendToPython method that hf_test.html expects
    sendToPython: function(messageType, data) {
        console.log('🔗 === sendToPython called ===');
        console.log('🔗 Type:', messageType);
        console.log('🔗 Data:', data);
        
        // Delegate to sendMessage with proper error handling
        try {
            this.sendMessage(messageType, data);
            console.log('🔗 ✅ sendToPython completed successfully');
        } catch (error) {
            console.error('🔗 ❌ sendToPython failed:', error);
            throw error;
        }
    },
    
    // 🔥 FIX: Add onMessage method for callback registration
    onMessage: function(messageType, callback) {
        console.log('🔗 === onMessage callback registered ===');
        console.log('🔗 Message type:', messageType);
        console.log('🔗 Callback:', typeof callback);
        
        // Store callback for later use
        if (!this.messageCallbacks) {
            this.messageCallbacks = {};
        }
        this.messageCallbacks[messageType] = callback;
        console.log('🔗 ✅ Callback registered for:', messageType);
    },
    
    // 🔥 FIX: Add method to trigger callbacks when messages are received
    triggerCallback: function(messageType, data) {
        console.log('🔗 === triggerCallback called ===');
        console.log('🔗 Message type:', messageType);
        console.log('🔗 Data:', data);
        
        if (this.messageCallbacks && this.messageCallbacks[messageType]) {
            try {
                console.log('🔗 ✅ Calling registered callback for:', messageType);
                this.messageCallbacks[messageType](data);
            } catch (error) {
                console.error('🔗 ❌ Error in callback:', error);
            }
        } else {
            console.warn('🔗 ⚠️ No callback registered for:', messageType);
        }
    },
    
    getStatus: function() {
        return {
            connected: this.connected,
            retryCount: this.retryCount,
            hasPythonBridge: !!this.pythonBridge,
            hasChannel: !!this.channel,
            qtAvailable: typeof qt !== 'undefined',
            webChannelTransportAvailable: typeof qt !== 'undefined' && typeof qt.webChannelTransport !== 'undefined',
            QWebChannelAvailable: typeof QWebChannel !== 'undefined'
        };
    }
};

// Start initialization
console.log('🔗 Starting AgentBridge initialization...');
window.AgentBridge.init();

// Add global status check function
window.checkBridgeStatus = function() {
    console.log('🔗 === Bridge Status ===');
    const status = window.AgentBridge.getStatus();
    for (const [key, value] of Object.entries(status)) {
        console.log('🔗', key + ':', value);
    }
    return status;
};

console.log('🔗 === JavaScript Bridge Setup Complete ===');
