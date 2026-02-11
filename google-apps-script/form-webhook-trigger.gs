/**
 * Google Apps Script: Form Submission Webhook Trigger
 *
 * This script triggers on Google Form submissions and sends the data
 * to a webhook endpoint with HMAC signature authentication.
 *
 * Setup Instructions:
 * 1. Open your Google Form
 * 2. Click Extensions > Apps Script
 * 3. Paste this code
 * 4. Save the project
 * 5. Set up Script Properties:
 *    - WEBHOOK_URL: Your webhook endpoint URL (e.g., https://your-domain.com/webhook/form-submission)
 *    - WEBHOOK_SECRET: Shared secret for HMAC signing (same as in your .env file)
 * 6. Set up trigger:
 *    - Click Triggers (clock icon) > Add Trigger
 *    - Function: onFormSubmit
 *    - Event source: From form
 *    - Event type: On form submit
 *    - Save
 * 7. Authorize the script when prompted
 */


/**
 * Main trigger function - runs when form is submitted
 *
 * @param {Object} e - Event object containing form response data
 */
function onFormSubmit(e) {
  try {
    Logger.log('Form submission triggered');

    // Get script properties (webhook URL and secret)
    var properties = PropertiesService.getScriptProperties();
    var webhookUrl = properties.getProperty('WEBHOOK_URL');
    var webhookSecret = properties.getProperty('WEBHOOK_SECRET');

    // Validate configuration
    if (!webhookUrl || !webhookSecret) {
      Logger.log('ERROR: WEBHOOK_URL or WEBHOOK_SECRET not configured in Script Properties');
      return;
    }

    // Extract form data
    var form = FormApp.getActiveForm();
    var formResponse = e.response;
    var itemResponses = formResponse.getItemResponses();

    // Build payload
    var payload = {
      form_id: form.getId(),
      response_id: formResponse.getId(),
      timestamp: new Date().toISOString(),
      responses: {}
    };

    // Extract all form field responses
    for (var i = 0; i < itemResponses.length; i++) {
      var itemResponse = itemResponses[i];
      var question = itemResponse.getItem().getTitle();
      var answer = itemResponse.getResponse();

      // Handle different response types
      if (Array.isArray(answer)) {
        answer = answer.join(', ');
      }

      payload.responses[question] = String(answer);
    }

    Logger.log('Payload prepared: ' + JSON.stringify(payload, null, 2));

    // Send webhook request
    var result = sendWebhook(webhookUrl, webhookSecret, payload);

    if (result.success) {
      Logger.log('Webhook sent successfully: ' + result.statusCode);
    } else {
      Logger.log('ERROR: Webhook failed: ' + result.error);
    }

  } catch (error) {
    Logger.log('ERROR in onFormSubmit: ' + error.toString());
  }
}


/**
 * Send webhook request with HMAC signature
 *
 * @param {string} url - Webhook endpoint URL
 * @param {string} secret - Shared secret for HMAC signing
 * @param {Object} payload - Data to send
 * @return {Object} Result object with success status
 */
function sendWebhook(url, secret, payload) {
  try {
    // Convert payload to JSON string
    var jsonPayload = JSON.stringify(payload);

    // Compute HMAC-SHA256 signature
    var signature = computeHmacSignature(jsonPayload, secret);

    Logger.log('Computed signature: ' + signature.substring(0, 16) + '...');

    // Prepare HTTP request options
    var options = {
      method: 'post',
      contentType: 'application/json',
      payload: jsonPayload,
      headers: {
        'X-Webhook-Signature': signature
      },
      muteHttpExceptions: true  // Don't throw on non-200 responses
    };

    // Send request
    var response = UrlFetchApp.fetch(url, options);
    var statusCode = response.getResponseCode();
    var responseText = response.getContentText();

    Logger.log('Webhook response status: ' + statusCode);
    Logger.log('Webhook response body: ' + responseText);

    // Check if successful
    if (statusCode >= 200 && statusCode < 300) {
      return {
        success: true,
        statusCode: statusCode,
        response: responseText
      };
    } else {
      return {
        success: false,
        statusCode: statusCode,
        error: 'HTTP ' + statusCode + ': ' + responseText
      };
    }

  } catch (error) {
    Logger.log('ERROR in sendWebhook: ' + error.toString());
    return {
      success: false,
      error: error.toString()
    };
  }
}


/**
 * Compute HMAC-SHA256 signature
 *
 * @param {string} message - Message to sign
 * @param {string} secret - Secret key
 * @return {string} Hex-encoded signature
 */
function computeHmacSignature(message, secret) {
  var signature = Utilities.computeHmacSha256Signature(message, secret);

  // Convert byte array to hex string
  var hexSignature = signature.map(function(byte) {
    // Convert byte to unsigned integer (0-255)
    var unsignedByte = byte & 0xFF;
    // Convert to hex and pad with zero if needed
    return ('0' + unsignedByte.toString(16)).slice(-2);
  }).join('');

  return hexSignature;
}


/**
 * Test function to verify webhook configuration
 * Run this manually to test your setup before setting up the trigger
 */
function testWebhook() {
  Logger.log('=== Testing Webhook Configuration ===');

  var properties = PropertiesService.getScriptProperties();
  var webhookUrl = properties.getProperty('WEBHOOK_URL');
  var webhookSecret = properties.getProperty('WEBHOOK_SECRET');

  Logger.log('WEBHOOK_URL: ' + (webhookUrl ? 'Set' : 'NOT SET'));
  Logger.log('WEBHOOK_SECRET: ' + (webhookSecret ? 'Set (length: ' + webhookSecret.length + ')' : 'NOT SET'));

  if (!webhookUrl || !webhookSecret) {
    Logger.log('ERROR: Please set WEBHOOK_URL and WEBHOOK_SECRET in Script Properties');
    return;
  }

  // Create test payload
  var testPayload = {
    form_id: 'test_form_id',
    response_id: 'test_response_id',
    timestamp: new Date().toISOString(),
    responses: {
      'Test Question 1': 'Test Answer 1',
      'Test Question 2': 'Test Answer 2',
      'Email': 'test@example.com'
    }
  };

  Logger.log('Sending test payload...');
  var result = sendWebhook(webhookUrl, webhookSecret, testPayload);

  if (result.success) {
    Logger.log('✓ TEST PASSED - Webhook sent successfully!');
    Logger.log('Response: ' + result.response);
  } else {
    Logger.log('✗ TEST FAILED - ' + result.error);
  }
}


/**
 * Setup function to guide users through configuration
 * Run this once to see setup instructions
 */
function showSetupInstructions() {
  Logger.log('=== Google Form Webhook Setup Instructions ===');
  Logger.log('');
  Logger.log('1. Configure Script Properties:');
  Logger.log('   - Click Project Settings (gear icon)');
  Logger.log('   - Scroll to Script Properties');
  Logger.log('   - Add property: WEBHOOK_URL = https://your-domain.com/webhook/form-submission');
  Logger.log('   - Add property: WEBHOOK_SECRET = your-shared-secret');
  Logger.log('');
  Logger.log('2. Set up Trigger:');
  Logger.log('   - Click Triggers (clock icon)');
  Logger.log('   - Click "Add Trigger"');
  Logger.log('   - Choose function: onFormSubmit');
  Logger.log('   - Event source: From form');
  Logger.log('   - Event type: On form submit');
  Logger.log('   - Click Save');
  Logger.log('');
  Logger.log('3. Test the setup:');
  Logger.log('   - Run the testWebhook() function');
  Logger.log('   - Check logs for results');
  Logger.log('');
  Logger.log('4. Test with real form:');
  Logger.log('   - Submit a test form response');
  Logger.log('   - Check webhook logs');
  Logger.log('   - Verify WhatsApp notification received');
  Logger.log('');
  Logger.log('=== End of Instructions ===');
}
