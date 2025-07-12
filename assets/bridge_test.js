/**
 * AgentBrowser - JavaScript Bridge Test
 * Test functions for QWebChannel communication with Python
 */

// Test suite for AgentBridge functionality
class BridgeTestSuite {
    constructor() {
        this.testResults = [];
        this.testCounter = 0;
    }

    // Initialize test suite
    init() {
        console.log('BridgeTestSuite initializing...');
        
        // Wait for AgentBridge to be ready
        this.waitForBridge(() => {
            console.log('AgentBridge is ready, starting tests...');
            this.runAllTests();
        });
    }

    // Wait for AgentBridge to be available
    waitForBridge(callback, timeout = 5000) {
        const startTime = Date.now();
        
        const checkBridge = () => {
            if (window.AgentBridge && window.AgentBridge.connected) {
                callback();
            } else if (Date.now() - startTime > timeout) {
                console.error('AgentBridge connection timeout');
                this.addTestResult('Bridge Connection', false, 'Connection timeout');
            } else {
                setTimeout(checkBridge, 100);
            }
        };
        
        checkBridge();
    }

    // Run all tests
    runAllTests() {
        console.log('Running all bridge tests...');
        
        // Test 1: Basic connection
        this.testConnection();
        
        // Test 2: Echo message
        setTimeout(() => this.testEcho(), 500);
        
        // Test 3: Python version
        setTimeout(() => this.testPythonVersion(), 1000);
        
        // Test 4: Bridge info
        setTimeout(() => this.testBridgeInfo(), 1500);
        
        // Test 5: ML request simulation
        setTimeout(() => this.testMLRequest(), 2000);
        
        // Test 6: Browser command
        setTimeout(() => this.testBrowserCommand(), 2500);
        
        // Test 7: Status updates
        setTimeout(() => this.testStatusUpdates(), 3000);
        
        // Display results
        setTimeout(() => this.displayResults(), 4000);
    }

    // Test 1: Basic connection
    testConnection() {
        console.log('Test 1: Basic connection');
        
        if (window.AgentBridge && window.AgentBridge.connected) {
            this.addTestResult('Basic Connection', true, 'AgentBridge connected successfully');
        } else {
            this.addTestResult('Basic Connection', false, 'AgentBridge not connected');
        }
    }

    // Test 2: Echo message
    testEcho() {
        console.log('Test 2: Echo message');
        
        if (window.pythonBridge && window.pythonBridge.echo_message) {
            const testMessage = 'Hello from JavaScript!';
            
            try {
                window.pythonBridge.echo_message(testMessage, (result) => {
                    if (result.includes('Echo:')) {
                        this.addTestResult('Echo Message', true, `Response: ${result}`);
                    } else {
                        this.addTestResult('Echo Message', false, `Unexpected response: ${result}`);
                    }
                });
            } catch (error) {
                this.addTestResult('Echo Message', false, `Error: ${error.message}`);
            }
        } else {
            this.addTestResult('Echo Message', false, 'echo_message method not available');
        }
    }

    // Test 3: Python version
    testPythonVersion() {
        console.log('Test 3: Python version');
        
        if (window.pythonBridge && window.pythonBridge.get_python_version) {
            try {
                window.pythonBridge.get_python_version((version) => {
                    if (version && version.includes('Python')) {
                        this.addTestResult('Python Version', true, `Version: ${version}`);
                    } else {
                        this.addTestResult('Python Version', false, `Invalid version: ${version}`);
                    }
                });
            } catch (error) {
                this.addTestResult('Python Version', false, `Error: ${error.message}`);
            }
        } else {
            this.addTestResult('Python Version', false, 'get_python_version method not available');
        }
    }

    // Test 4: Bridge info
    testBridgeInfo() {
        console.log('Test 4: Bridge info');
        
        if (window.pythonBridge && window.pythonBridge.get_bridge_info) {
            try {
                window.pythonBridge.get_bridge_info((info) => {
                    if (info && typeof info === 'object') {
                        this.addTestResult('Bridge Info', true, `Info: ${JSON.stringify(info)}`);
                    } else {
                        this.addTestResult('Bridge Info', false, `Invalid info: ${info}`);
                    }
                });
            } catch (error) {
                this.addTestResult('Bridge Info', false, `Error: ${error.message}`);
            }
        } else {
            this.addTestResult('Bridge Info', false, 'get_bridge_info method not available');
        }
    }

    // Test 5: ML request simulation
    testMLRequest() {
        console.log('Test 5: ML request simulation');
        
        // Register callback for ML result
        window.AgentBridge.onMessage('ml_result_test_123', (result) => {
            console.log('ML Result received:', result);
            this.addTestResult('ML Request', true, `ML result: ${JSON.stringify(result)}`);
        });
        
        // Send ML request
        const mlRequest = {
            request_id: 'test_123',
            task_type: 'text_classification',
            parameters: {
                text: 'This is a test message for classification',
                model: 'test_model'
            }
        };
        
        try {
            window.AgentBridge.sendToPython('ml_request', mlRequest);
            
            // Set timeout for ML request
            setTimeout(() => {
                if (!this.testResults.some(r => r.test === 'ML Request')) {
                    this.addTestResult('ML Request', false, 'ML request timeout');
                }
            }, 2000);
        } catch (error) {
            this.addTestResult('ML Request', false, `Error: ${error.message}`);
        }
    }

    // Test 6: Browser command
    testBrowserCommand() {
        console.log('Test 6: Browser command');
        
        const browserCommand = {
            command: 'navigate',
            parameters: {
                url: 'https://example.com'
            }
        };
        
        try {
            window.AgentBridge.sendToPython('browser_command', browserCommand);
            this.addTestResult('Browser Command', true, 'Browser command sent successfully');
        } catch (error) {
            this.addTestResult('Browser Command', false, `Error: ${error.message}`);
        }
    }

    // Test 7: Status updates
    testStatusUpdates() {
        console.log('Test 7: Status updates');
        
        // Register callback for status updates
        window.AgentBridge.onMessage('status_test', (message) => {
            console.log('Status update received:', message);
            this.addTestResult('Status Updates', true, `Status: ${message}`);
        });
        
        // Request status update from Python
        try {
            window.AgentBridge.sendToPython('status_request', {
                type: 'test',
                message: 'Testing status updates'
            });
            
            // Set timeout for status update
            setTimeout(() => {
                if (!this.testResults.some(r => r.test === 'Status Updates')) {
                    this.addTestResult('Status Updates', false, 'Status update timeout');
                }
            }, 1500);
        } catch (error) {
            this.addTestResult('Status Updates', false, `Error: ${error.message}`);
        }
    }

    // Add test result
    addTestResult(testName, passed, message) {
        const result = {
            test: testName,
            passed: passed,
            message: message,
            timestamp: new Date().toISOString()
        };
        
        this.testResults.push(result);
        console.log(`Test ${testName}: ${passed ? 'PASSED' : 'FAILED'} - ${message}`);
        
        // Update UI if available
        this.updateTestUI(result);
    }

    // Update test UI
    updateTestUI(result) {
        const testResultsDiv = document.getElementById('test-results');
        if (testResultsDiv) {
            const resultDiv = document.createElement('div');
            resultDiv.className = `test-result ${result.passed ? 'passed' : 'failed'}`;
            resultDiv.innerHTML = `
                <span class="test-name">${result.test}</span>
                <span class="test-status">${result.passed ? 'PASSED' : 'FAILED'}</span>
                <span class="test-message">${result.message}</span>
            `;
            testResultsDiv.appendChild(resultDiv);
        }
    }

    // Display all results
    displayResults() {
        console.log('=== Bridge Test Results ===');
        
        const passed = this.testResults.filter(r => r.passed).length;
        const total = this.testResults.length;
        
        console.log(`Total tests: ${total}`);
        console.log(`Passed: ${passed}`);
        console.log(`Failed: ${total - passed}`);
        console.log(`Success rate: ${Math.round((passed / total) * 100)}%`);
        
        this.testResults.forEach(result => {
            console.log(`${result.test}: ${result.passed ? 'PASSED' : 'FAILED'} - ${result.message}`);
        });
        
        // Update summary UI
        const summaryDiv = document.getElementById('test-summary');
        if (summaryDiv) {
            summaryDiv.innerHTML = `
                <h3>Test Summary</h3>
                <p>Total tests: ${total}</p>
                <p>Passed: ${passed}</p>
                <p>Failed: ${total - passed}</p>
                <p>Success rate: ${Math.round((passed / total) * 100)}%</p>
            `;
        }
    }

    // Get test results
    getResults() {
        return this.testResults;
    }
}

// Initialize test suite when document is ready
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded, initializing BridgeTestSuite...');
    
    const testSuite = new BridgeTestSuite();
    window.bridgeTestSuite = testSuite;
    
    // Start tests after a short delay
    setTimeout(() => {
        testSuite.init();
    }, 1000);
});

// Manual test trigger
function runBridgeTests() {
    if (window.bridgeTestSuite) {
        window.bridgeTestSuite.runAllTests();
    } else {
        console.error('BridgeTestSuite not initialized');
    }
}
