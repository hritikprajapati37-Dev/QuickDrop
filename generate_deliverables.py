import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

test_cases = [
    # Category A: Installation and Launch
    {
        "id": "INST-001",
        "module": "Installation & Launch",
        "scenario": "App Installation and First Launch with Splash Screen Animation",
        "preconditions": "App APK (app-debug(2).apk) installed on clean Android device/emulator (API 24+).",
        "steps": "1. Tap QuickDrop app icon from launcher.\n2. Observe app startup and splash screen.",
        "test_data": "QuickDrop APK, Android 11+",
        "expected_result": "App launches successfully within 2 seconds. Splash screen displays logo with smooth scale/fade animation, then transitions to Login or Account Selection screen.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Functional"
    },
    {
        "id": "INST-002",
        "module": "Installation & Launch",
        "scenario": "App Startup and Crash-Free Initialization",
        "preconditions": "Device connected to internet (Wi-Fi/Cellular).",
        "steps": "1. Launch app.\n2. Verify network connectivity handling.\n3. Check logcat for uncaught exceptions.",
        "test_data": "Active network connection",
        "expected_result": "App initializes without crashing. Network client (ApiClient) connects to production endpoint (https://quickdrop-bhd9.onrender.com).",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Performance"
    },
    {
        "id": "INST-003",
        "module": "Installation & Launch",
        "scenario": "Session Persistence on App Restart",
        "preconditions": "User is logged in as Sender or Partner with active auth token saved in EncryptedSharedPreferences.",
        "steps": "1. Force close the app while logged in.\n2. Relaunch the application.",
        "test_data": "Saved Auth Token in SecureQuickDropPrefs",
        "expected_result": "App detects existing valid session token and redirects directly to respective Dashboard without prompting login.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Functional"
    },

    # Category B: Authentication and User Roles
    {
        "id": "AUTH-001",
        "module": "Authentication",
        "scenario": "Mobile Number Validation and OTP Request",
        "preconditions": "User is on LoginFragment.",
        "steps": "1. Leave phone number empty and click 'Send OTP'.\n2. Enter invalid phone number (e.g., '12345') and click 'Send OTP'.\n3. Enter valid 10-digit mobile number ('9876543210') and click 'Send OTP'.",
        "test_data": "Phone: '9876543210'",
        "expected_result": "1. Error message: 'Please enter your mobile number'.\n2. Error message: 'Enter a valid 10-digit mobile number'.\n3. OTP container becomes visible, mock OTP ('1234') is auto-filled, Toast confirms OTP sent.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Functional"
    },
    {
        "id": "AUTH-002",
        "module": "Authentication",
        "scenario": "Login with Valid Credentials (Sender Role)",
        "preconditions": "Valid phone number entered and OTP requested.",
        "steps": "1. Enter mock OTP '1234'.\n2. Click 'Login'.\n3. Wait for API response.",
        "test_data": "Phone: '9876543210', OTP: '1234'",
        "expected_result": "ApiClient.login executes, returns token and role='SENDER'. Session is registered in EncryptedSharedPreferences. Navigates to Sender Dashboard with success Toast.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Functional"
    },
    {
        "id": "AUTH-003",
        "module": "Authentication",
        "scenario": "Login with Invalid OTP",
        "preconditions": "OTP requested.",
        "steps": "1. Enter incorrect OTP ('9999').\n2. Click 'Login'.",
        "test_data": "OTP: '9999'",
        "expected_result": "Error message displayed on OTP field: 'Please enter valid OTP (1234)' and Toast shows 'Invalid or expired OTP'. Login blocked.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Negative"
    },
    {
        "id": "AUTH-004",
        "module": "Authentication",
        "scenario": "Sender Sign Up Workflow",
        "preconditions": "User clicks 'Create Account' from LoginFragment, navigating to AccountSelectionFragment then SenderSignUpFragment.",
        "steps": "1. Enter Name, Phone (10 digits), Email, Password.\n2. Click 'Sign Up'.",
        "test_data": "Name: 'John Doe', Phone: '9123456789', Email: 'john@example.com', Password: 'password123'",
        "expected_result": "ApiClient.signup registers user on backend, returns success response, saves session, and navigates to Sender Dashboard.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Functional"
    },
    {
        "id": "AUTH-005",
        "module": "Authentication",
        "scenario": "Partner Sign Up Workflow",
        "preconditions": "User selects Partner role in AccountSelectionFragment, navigating to PartnerSignUpFragment.",
        "steps": "1. Fill partner registration details (Name, Phone, Vehicle Number, License info).\n2. Click 'Register'.",
        "test_data": "Name: 'Partner Alex', Phone: '9988776655', Vehicle: 'KA-01-AB-1234'",
        "expected_result": "Account registered with role='PARTNER', session stored, navigates to Partner Dashboard.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Functional"
    },

    # Category C: UI and Navigation
    {
        "id": "NAV-001",
        "module": "UI & Navigation",
        "scenario": "Bottom Navigation and Fragment Transitions (Sender)",
        "preconditions": "Logged in as Sender.",
        "steps": "1. Tap bottom navigation items (Home, Deliveries, Profile).\n2. Verify fragment container updates smoothly.",
        "test_data": "Navigation graph actions",
        "expected_result": "Fragments switch correctly corresponding to SenderDashboardFragment, OrderHistorySenderFragment, SenderProfileFragment.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "UI"
    },
    {
        "id": "NAV-002",
        "module": "UI & Navigation",
        "scenario": "Back Button Handling across Navigation Stack",
        "preconditions": "User navigated 2-3 levels deep into order creation or details.",
        "steps": "1. Press device hardware back button or toolbar back arrow.",
        "test_data": "Nav controller back stack",
        "expected_result": "App pops back stack correctly, returning to previous screen without crashing or exiting app unexpectedly.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "UI"
    },
    {
        "id": "NAV-003",
        "module": "UI & Navigation",
        "scenario": "Edge-to-Edge Layout and System Bar Insets",
        "preconditions": "App running on Android 15 device with gesture navigation.",
        "steps": "1. Inspect top toolbar and bottom action buttons in CreateDeliveryFragment and OrderTrackingFragment.",
        "test_data": "System window insets",
        "expected_result": "UI content respects system window insets, not obscured by status bar or gesture navigation bar.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Low",
        "type": "UI"
    },
    {
        "id": "NAV-004",
        "module": "UI & Navigation",
        "scenario": "Keyboard Behavior on Form Input (CreateDeliveryFragment)",
        "preconditions": "User focused on input fields in CreateDeliveryFragment.",
        "steps": "1. Tap on pickup address or package weight input.\n2. Observe soft keyboard appearance and scroll behavior.",
        "test_data": "Input text fields",
        "expected_result": "Soft keyboard appears, layout scrolls automatically so focused input field remains fully visible.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "UI"
    },
    {
        "id": "NAV-005",
        "module": "UI & Navigation",
        "scenario": "Small-Screen Compatibility (Compact Viewport)",
        "preconditions": "App tested on small screen device (e.g., 4.7-inch display).",
        "steps": "1. Navigate through Dashboard, Order Details, and Profile screens.",
        "test_data": "Screen resolution 720x1280",
        "expected_result": "All UI elements scale correctly, texts wrap properly, buttons remain tappable without horizontal scrolling.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "UI"
    },

    # Category D: Delivery Partner Workflow
    {
        "id": "PART-001",
        "module": "Delivery Partner",
        "scenario": "Partner Online/Offline Availability Toggle",
        "preconditions": "Logged in as Delivery Partner on PartnerDashboardFragment.",
        "steps": "1. Toggle availability switch to Online.\n2. Verify API call `updatePartnerStatus` is triggered.\n3. Toggle switch to Offline.",
        "test_data": "Status: Online / Offline",
        "expected_result": "Partner availability status updates successfully on backend; available requests list updates accordingly.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Functional"
    },
    {
        "id": "PART-002",
        "module": "Delivery Partner",
        "scenario": "View Available Delivery Requests",
        "preconditions": "Partner is Online and on AvailableRequestsFragment.",
        "steps": "1. Pull to refresh or view list of available orders.\n2. Verify order details (pickup, drop, distance, earnings).",
        "test_data": "Request #QD-9287, Earnings: ₹120",
        "expected_result": "List displays correct unassigned delivery requests with accurate pickup and destination addresses.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Functional"
    },
    {
        "id": "PART-003",
        "module": "Delivery Partner",
        "scenario": "Accept Delivery Request",
        "preconditions": "Viewing an available delivery request in DeliveryRequestDetailsFragment.",
        "steps": "1. Click 'Accept Delivery' button.\n2. Verify `ApiClient.acceptRequest` call.",
        "test_data": "Order ID: 'ORD-123'",
        "expected_result": "Order is accepted successfully, removed from available pool, and navigation transitions to DeliveryInProgressFragment / PickupConfirmationFragment.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Functional"
    },
    {
        "id": "PART-004",
        "module": "Delivery Partner",
        "scenario": "Prevent Duplicate Acceptance",
        "preconditions": "Order already accepted by another partner or already in progress.",
        "steps": "1. Attempt to accept an already assigned order.",
        "test_data": "Assigned Order ID",
        "expected_result": "Backend/API returns error, app displays toast 'Request already accepted or unavailable', preventing duplicate assignment.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Negative"
    },
    {
        "id": "PART-005",
        "module": "Delivery Partner",
        "scenario": "Pickup Location Navigation and Arrival Verification",
        "preconditions": "Order accepted, partner heading to pickup.",
        "steps": "1. View pickup location on map (`PartnerMapFragment`).\n2. Click 'Arrived at Pickup' (`ApiClient.arrivedPickup`).",
        "test_data": "Pickup: 123 Tech Park",
        "expected_result": "Status updates to 'Arrived at Pickup', notification sent to sender, pickup verification UI unlocked.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Functional"
    },
    {
        "id": "PART-006",
        "module": "Delivery Partner",
        "scenario": "Pickup OTP / Verification",
        "preconditions": "Partner at pickup location.",
        "steps": "1. Enter pickup verification code/OTP.\n2. Click 'Verify Pickup' (`ApiClient.verifyPickup`).",
        "test_data": "OTP: '1234'",
        "expected_result": "Pickup verified successfully, order transitions to delivery in progress towards destination.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Functional"
    },
    {
        "id": "PART-007",
        "module": "Delivery Partner",
        "scenario": "Destination Delivery and Proof of Delivery",
        "preconditions": "Package picked up, partner arrived at destination (`DestinationDeliveryFragment`).",
        "steps": "1. Click 'Arrived at Destination'.\n2. Capture Proof of Delivery (Photo/Signature/OTP via `ProofOfDeliveryFragment`).\n3. Click 'Complete Delivery'.",
        "test_data": "Destination: 456 Elm Street, Delivery OTP: '5678'",
        "expected_result": "`ApiClient.verifyDelivery` succeeds, delivery status updated to COMPLETED, earnings credited, navigates to DeliveryCompletedFragment.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Functional"
    },
    {
        "id": "PART-008",
        "module": "Delivery Partner",
        "scenario": "Delivery History and Earnings Report",
        "preconditions": "Partner completed multiple deliveries.",
        "steps": "1. Navigate to EarningsFragment and DeliveryHistoryPartnerFragment.\n2. Verify total earnings and completed order records.",
        "test_data": "Completed orders list",
        "expected_result": "Earnings breakdown and completed delivery history display accurate calculations and timestamps.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "Functional"
    },

    # Category E: Sender/Customer Workflow
    {
        "id": "SEND-001",
        "module": "Sender Workflow",
        "scenario": "Create Delivery Order Form Validation",
        "preconditions": "Logged in as Sender, on CreateDeliveryFragment.",
        "steps": "1. Leave pickup or destination address empty and click 'Continue'.\n2. Fill valid addresses, package type, and weight.",
        "test_data": "Pickup: '123 Tech Park', Destination: '456 Elm Street', Weight: '2.5 kg'",
        "expected_result": "1. Validation error prompts user for missing fields.\n2. With valid data, proceeds to OrderConfirmationFragment / PaymentFragment.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Functional"
    },
    {
        "id": "SEND-002",
        "module": "Sender Workflow",
        "scenario": "Order Creation and Summary Confirmation",
        "preconditions": "Delivery details filled in CreateDeliveryFragment.",
        "steps": "1. Review order summary (pickup, drop, estimated charge e.g. ₹150).\n2. Confirm order creation (`ApiClient.createOrder`).",
        "test_data": "Charge: ₹150",
        "expected_result": "Order is created on backend, returning order ID, transitioning to PaymentFragment or OrderTrackingFragment.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Functional"
    },
    {
        "id": "SEND-003",
        "module": "Sender Workflow",
        "scenario": "Live Order Tracking",
        "preconditions": "Order placed and assigned to partner.",
        "steps": "1. Navigate to OrderTrackingFragment for active order.\n2. Observe live status updates (Pickup -> In Transit -> Delivered).",
        "test_data": "Order ID: 'ORD-987'",
        "expected_result": "Tracking screen displays real-time timeline status and partner location updates.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Functional"
    },
    {
        "id": "SEND-004",
        "module": "Sender Workflow",
        "scenario": "Sender Order History",
        "preconditions": "Sender has past orders.",
        "steps": "1. Navigate to OrderHistorySenderFragment.",
        "test_data": "Past orders list",
        "expected_result": "List displays past orders with status badges (Completed, Cancelled, In Progress) and details.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "Functional"
    },
    {
        "id": "SEND-005",
        "module": "Sender Workflow",
        "scenario": "Feedback Submission",
        "preconditions": "Delivery completed.",
        "steps": "1. Open FeedbackFragment for completed order.\n2. Select rating (e.g. 5 stars), enter comment, and submit.",
        "test_data": "Rating: 5, Comment: 'Great service!'",
        "expected_result": "`ApiClient.submitFeedback` succeeds, navigates to FeedbackSubmittedFragment.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Low",
        "type": "Functional"
    },
    {
        "id": "SEND-006",
        "module": "Sender Workflow",
        "scenario": "Profile Management and Editing",
        "preconditions": "On SenderProfileFragment.",
        "steps": "1. Click 'Edit Profile', modify name/email, and save (`ApiClient.updateProfile`).",
        "test_data": "Updated Name: 'Johnathan Doe'",
        "expected_result": "Profile updates successfully and reflects changes in UI and backend session.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "Functional"
    },

    # Category F: Business Workflow
    {
        "id": "BIZ-001",
        "module": "Business Workflow",
        "scenario": "Business Bulk Order Management",
        "preconditions": "Logged in as Business/Merchant account.",
        "steps": "1. Access Business Dashboard.\n2. Review active and past batch orders.",
        "test_data": "Merchant account credentials",
        "expected_result": "Business dashboard displays enterprise delivery metrics and batch order management tools.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "Functional"
    },
    {
        "id": "BIZ-002",
        "module": "Business Workflow",
        "scenario": "Business Delivery Request Creation with Priority Dispatch",
        "preconditions": "Creating delivery from business account.",
        "steps": "1. Fill multi-item or priority delivery parameters.\n2. Submit request.",
        "test_data": "Priority delivery tag",
        "expected_result": "Order flagged with priority dispatch for quick partner pickup.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "Functional"
    },

    # Category G: Payments
    {
        "id": "PAY-001",
        "module": "Payments",
        "scenario": "Online Payment Success (Razorpay / Gateway Integration)",
        "preconditions": "On PaymentFragment for an unpaid order.",
        "steps": "1. Select online payment method.\n2. Click 'Pay Now' (`ApiClient.payOrder`).\n3. Simulate successful payment gateway response.",
        "test_data": "Amount: ₹150, Payment Method: UPI/Card",
        "expected_result": "Payment processes successfully, navigates to PaymentSuccessFragment, and order status updates to Paid.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Integration"
    },
    {
        "id": "PAY-002",
        "module": "Payments",
        "scenario": "Payment Failure and Retry Handling",
        "preconditions": "On PaymentFragment.",
        "steps": "1. Initiate payment and simulate gateway cancellation or failure.",
        "test_data": "Declined card / Cancelled UPI",
        "expected_result": "App catches payment failure error, displays failure message, and allows user to retry payment without duplicating order records.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Negative"
    },
    {
        "id": "PAY-003",
        "module": "Payments",
        "scenario": "Delivery Charge Calculation Consistency",
        "preconditions": "Entering pickup and destination addresses.",
        "steps": "1. Check calculated delivery fee based on distance and package weight.",
        "test_data": "Distance: 5 km, Weight: 2 kg",
        "expected_result": "Delivery charge calculation matches pricing rules consistently.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "Functional"
    },
    {
        "id": "PAY-004",
        "module": "Payments",
        "scenario": "Duplicate Payment Prevention",
        "preconditions": "Order already marked as paid.",
        "steps": "1. Attempt to pay for an already paid order.",
        "test_data": "Paid Order ID",
        "expected_result": "System prevents duplicate payment initiation and displays 'Order already paid' message.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Negative"
    },
    {
        "id": "PAY-005",
        "module": "Payments",
        "scenario": "Transaction History and Payment Status Consistency",
        "preconditions": "Completed multiple orders with various payment statuses.",
        "steps": "1. View order history and payment receipts.",
        "test_data": "Receipt logs",
        "expected_result": "Payment statuses (Paid/Unpaid/Failed) match backend transaction logs accurately.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "Functional"
    },

    # Category H: Database and Backend
    {
        "id": "DB-001",
        "module": "Database & Backend",
        "scenario": "CRUD Operations on Orders and Profiles",
        "preconditions": "Connected to Render backend API.",
        "steps": "1. Create order (Create), Read order details (Read), Update profile/status (Update).",
        "test_data": "API payloads",
        "expected_result": "Backend successfully processes all CRUD requests with correct JSON response codes (200/201).",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Integration"
    },
    {
        "id": "DB-002",
        "module": "Database & Backend",
        "scenario": "Relationship and Foreign-Key Integrity (Partner Assignment)",
        "preconditions": "Order accepted by partner.",
        "steps": "1. Query order details from backend to verify partner ID linkage.",
        "test_data": "Order ID & Partner ID association",
        "expected_result": "Order record correctly references the assigned partner ID without orphaned references.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Integration"
    },
    {
        "id": "DB-003",
        "module": "Database & Backend",
        "scenario": "Concurrent Request Acceptance Handling",
        "preconditions": "Two partners attempt to accept the same available request simultaneously.",
        "steps": "1. Trigger concurrent accept requests from two client sessions for Order #QD-9287.",
        "test_data": "Concurrent API requests",
        "expected_result": "First request succeeds; second request receives conflict/error response indicating request is no longer available.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Integration"
    },
    {
        "id": "DB-004",
        "module": "Database & Backend",
        "scenario": "Network Failure and Automatic Retry / Error Handling",
        "preconditions": "Device network disconnected during API call.",
        "steps": "1. Disable Wi-Fi/Cellular data.\n2. Attempt to fetch orders or submit delivery update.",
        "test_data": "No network connection",
        "expected_result": "ApiClient handles timeout/socket exception gracefully, invoking onError callback with clear error message.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Negative"
    },
    {
        "id": "DB-005",
        "module": "Database & Backend",
        "scenario": "Data State Consistency Across App Restarts",
        "preconditions": "Active delivery in progress.",
        "steps": "1. Kill app while delivery is in 'In Progress' state.\n2. Relaunch app.",
        "test_data": "Active delivery state",
        "expected_result": "App queries active delivery API (`getPartnerActiveDelivery`) and restores the exact active delivery screen state upon restart.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Integration"
    },

    # Category I: Admin
    {
        "id": "ADM-001",
        "module": "Admin",
        "scenario": "Admin Role Authentication and Access Restrictions",
        "preconditions": "Logging in with admin credentials.",
        "steps": "1. Attempt admin login via supported auth channels.\n2. Verify access to admin management console.",
        "test_data": "Admin role token",
        "expected_result": "Admin features accessible only to authorized admin role; regular users restricted with 403 Forbidden.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "Security"
    },
    {
        "id": "ADM-002",
        "module": "Admin",
        "scenario": "System-wide Order Monitoring and Dispute Management",
        "preconditions": "Logged in as Admin.",
        "steps": "1. View all active platform orders and partner statuses.",
        "test_data": "Admin dashboard view",
        "expected_result": "Admin can monitor platform transactions and manage user/partner support issues.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "Functional"
    },

    # Category J: Negative and Edge Cases
    {
        "id": "NEG-001",
        "module": "Negative & Edge Cases",
        "scenario": "Repeated Rapid Button Taps (Debouncing)",
        "preconditions": "On action buttons (Accept Request, Submit Order, Pay).",
        "steps": "1. Rapidly double/triple tap 'Accept Delivery' or 'Pay Now' button.",
        "test_data": "Multiple rapid click events",
        "expected_result": "App prevents duplicate API calls or network spamming (button disabled during processing or debounced).",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Performance"
    },
    {
        "id": "NEG-002",
        "module": "Negative & Edge Cases",
        "scenario": "Expired or Invalid OTP Entry",
        "preconditions": "Pickup or delivery OTP verification step.",
        "steps": "1. Enter incorrect 4-digit OTP code ('0000').\n2. Click verify.",
        "test_data": "Invalid OTP: '0000'",
        "expected_result": "Error displayed, verification rejected, transaction proceeds only upon correct OTP entry.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Negative"
    },
    {
        "id": "NEG-003",
        "module": "Negative & Edge Cases",
        "scenario": "App Backgrounding During Critical Network Operation",
        "preconditions": "Initiating payment or order creation.",
        "steps": "1. Trigger payment.\n2. Immediately press Home to background app.\n3. Return to app after 5 seconds.",
        "test_data": "Lifecycle transition",
        "expected_result": "App handles backgrounding gracefully, restoring state or displaying accurate transaction result upon return.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "Functional"
    },
    {
        "id": "NEG-004",
        "module": "Negative & Edge Cases",
        "scenario": "Camera / Location Permission Denial",
        "preconditions": "Fresh app installation without granted permissions.",
        "steps": "1. Attempt to open Map or Proof of Delivery camera capture.\n2. Deny camera/location runtime permission prompts.",
        "test_data": "Permission denied state",
        "expected_result": "App displays clear rationale dialog or graceful fallback without crashing.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Security"
    },
    {
        "id": "NEG-005",
        "module": "Negative & Edge Cases",
        "scenario": "Server Error (500 Internal Server Error) Handling",
        "preconditions": "Backend returns HTTP 500 response.",
        "steps": "1. Perform action triggering server error endpoint.",
        "test_data": "HTTP 500 response",
        "expected_result": "ApiClient catches error, invokes onError with message, and app displays user-friendly error Toast/Dialog.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Negative"
    },
    {
        "id": "NEG-006",
        "module": "Negative & Edge Cases",
        "scenario": "Extremely Long Input Text in Address Fields",
        "preconditions": "On CreateDeliveryFragment address input.",
        "steps": "1. Paste 500+ characters into pickup address field.",
        "test_data": "Long string input",
        "expected_result": "Input field handles length restriction or wraps correctly without breaking layout or causing database overflow.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Low",
        "type": "Negative"
    },

    # Category K: Security and Privacy
    {
        "id": "SEC-001",
        "module": "Security & Privacy",
        "scenario": "Unauthorized Direct Screen Access Prevention",
        "preconditions": "User is logged out (no active token in EncryptedSharedPreferences).",
        "steps": "1. Attempt deep link or direct navigation into Dashboard or Order Creation fragments.",
        "test_data": "Unauthenticated session",
        "expected_result": "App checks session, redirects unauthorized user back to LoginFragment.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Security"
    },
    {
        "id": "SEC-002",
        "module": "Security & Privacy",
        "scenario": "Sensitive Data Encryption (EncryptedSharedPreferences)",
        "preconditions": "User logged in with token and personal phone number.",
        "steps": "1. Inspect app private shared preferences storage using developer tools / device file explorer.",
        "test_data": "SecureQuickDropPrefs XML file",
        "expected_result": "Auth token and sensitive user credentials are encrypted using AES256_GCM / AES256_SIV via EncryptedSharedPreferences, preventing plain text exposure.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Security"
    },
    {
        "id": "SEC-003",
        "module": "Security & Privacy",
        "scenario": "Customer Contact Information Protection",
        "preconditions": "Partner viewing delivery details.",
        "steps": "1. Verify masking or secure handling of customer phone numbers and addresses.",
        "test_data": "Order contact data",
        "expected_result": "Contact details are restricted to authorized delivery lifecycle stages and not leaked or logged in plaintext logcat.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Security"
    },
    {
        "id": "SEC-004",
        "module": "Security & Privacy",
        "scenario": "HTTPS SSL/TLS Certificate Pinning & Secure API Communication",
        "preconditions": "Network requests made to backend.",
        "steps": "1. Verify all API requests use HTTPS protocol (`https://quickdrop-bhd9.onrender.com`).",
        "test_data": "API URL scheme",
        "expected_result": "All network traffic is encrypted via TLS over HTTPS, preventing man-in-the-middle sniffing of credentials.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Critical",
        "type": "Security"
    },

    # Category L: Compatibility and Usability
    {
        "id": "COMP-001",
        "module": "Compatibility & Usability",
        "scenario": "Android Version Compatibility (API 24 to API 35+)",
        "preconditions": "App installed across Android 7.0 (Nougat) up to Android 15/16.",
        "steps": "1. Launch and test core flows on Android 7.0, Android 11, and Android 15 devices.",
        "test_data": "Multiple Android SDK versions",
        "expected_result": "App runs stably across target SDK range without version-specific crashes or deprecated API failures.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "High",
        "type": "Compatibility"
    },
    {
        "id": "COMP-002",
        "module": "Compatibility & Usability",
        "scenario": "Portrait and Landscape Orientation Behavior",
        "preconditions": "App running on Tablet or Foldable device.",
        "steps": "1. Rotate device between Portrait and Landscape modes.",
        "test_data": "Orientation changes",
        "expected_result": "Layouts adapt gracefully or maintain proper portrait constraint without clipping critical action buttons.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Medium",
        "type": "Compatibility"
    },
    {
        "id": "COMP-003",
        "module": "Compatibility & Usability",
        "scenario": "Accessibility and Text Contrast / Scaling",
        "preconditions": "Device font size set to Large / Display scaling enabled.",
        "steps": "1. Verify UI text scaling and touch target sizes (minimum 48x48dp).",
        "test_data": "System font scaling settings",
        "expected_result": "Text remains legible and buttons remain easily tappable when system font size is increased.",
        "actual_result": "",
        "status": "Not Executed",
        "priority": "Low",
        "type": "UI"
    }
]

# Create Excel Workbook
wb = openpyxl.Workbook()
wb.remove(wb.active)

modules_map = {
    "Auth & Session": ["Installation & Launch", "Authentication", "Security & Privacy"],
    "Sender & Business": ["Sender Workflow", "Business Workflow"],
    "Partner Workflow": ["Delivery Partner"],
    "Payments & Backend": ["Payments", "Database & Backend"],
    "UI, Admin & Edge": ["UI & Navigation", "Admin", "Negative & Edge Cases", "Compatibility & Usability"]
}

header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
regular_font = Font(name="Calibri", size=10)
border_thin = Border(left=Side(style='thin', color='D9D9D9'),
                     right=Side(style='thin', color='D9D9D9'),
                     top=Side(style='thin', color='D9D9D9'),
                     bottom=Side(style='thin', color='D9D9D9'))

for sheet_title, mod_list in modules_map.items():
    ws = wb.create_sheet(title=sheet_title)
    headers = [
        "Test Case ID", "Module", "Test Scenario", "Preconditions",
        "Test Steps", "Test Data", "Expected Result", "Actual Result",
        "Status", "Priority", "Test Type"
    ]
    ws.append(headers)

    for col_num in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ws.row_dimensions[1].height = 25

    sheet_cases = [tc for tc in test_cases if tc["module"] in mod_list]

    for row_idx, tc in enumerate(sheet_cases, start=2):
        row_data = [
            tc["id"], tc["module"], tc["scenario"], tc["preconditions"],
            tc["steps"], tc["test_data"], tc["expected_result"], tc["actual_result"],
            tc["status"], tc["priority"], tc["type"]
        ]
        ws.append(row_data)
        ws.row_dimensions[row_idx].height = 45

        for col_idx in range(1, len(row_data) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.font = regular_font
            cell.border = border_thin
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 40)

wb.save("QuickDrop_Test_Cases.xlsx")
print("QuickDrop_Test_Cases.xlsx generated successfully.")

# Create Word Document (.docx)
doc = Document()

sections = doc.sections
for section in sections:
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

title_p = doc.add_paragraph()
title_p.paragraph_format.space_after = Pt(4)
title_run = title_p.add_run("QuickDrop Android App - Comprehensive Test Documentation")
title_run.font.name = "Calibri"
title_run.font.size = Pt(22)
title_run.font.bold = True
title_run.font.color.rgb = RGBColor(31, 78, 120)

sub_p = doc.add_paragraph()
sub_p.paragraph_format.space_after = Pt(18)
sub_run = sub_p.add_run("Platform Testing Report & Complete Test Case Suite")
sub_run.font.name = "Calibri"
sub_run.font.size = Pt(14)
sub_run.font.color.rgb = RGBColor(89, 89, 89)

doc.add_heading("1. Project Overview", level=1)
doc.add_paragraph(
    "QuickDrop is a local delivery platform connecting senders/businesses with delivery partners. "
    "The application includes comprehensive workflows such as mobile OTP authentication, delivery requests creation, "
    "pickup verification, destination delivery with proof of delivery, secure payments (Razorpay integration), "
    "real-time order tracking, delivery history, partner earnings, and profile management. "
    "This document provides the complete test case suite generated from the actual implementation "
    "in the Android Studio codebase and APK (app-debug(2).apk), targeting the Render backend API "
    "(https://quickdrop-bhd9.onrender.com)."
)

doc.add_heading("2. Scope & Assumptions", level=1)
doc.add_paragraph(
    "Scope covers all implemented UI fragments, database persistence (EncryptedSharedPreferences), API integrations (ApiClient), "
    "and user role navigation. Assumptions include stable network connectivity during API integration testing, "
    "availability of mock OTP ('1234') for authentication testing, and test device compatibility running Android 7.0 (API 24) or higher."
)

doc.add_heading("3. Testing Prerequisites", level=1)
doc.add_paragraph(
    "• Android Emulator or Physical Device running Android 7.0+\n"
    "• QuickDrop Debug APK (`app-debug(2).apk`) installed\n"
    "• Active internet connection to reach backend `https://quickdrop-bhd9.onrender.com`\n"
    "• Test credentials: Mobile `9876543210`, OTP `1234`"
)

doc.add_heading("4. Test Execution Summary", level=1)
doc.add_paragraph(
    f"Total Test Cases Generated: {len(test_cases)}\n"
    "• Installation & Launch: 3\n"
    "• Authentication & Roles: 5\n"
    "• UI & Navigation: 5\n"
    "• Delivery Partner Workflow: 8\n"
    "• Sender Workflow: 6\n"
    "• Business Workflow: 2\n"
    "• Payments: 5\n"
    "• Database & Backend: 5\n"
    "• Admin: 2\n"
    "• Negative & Edge Cases: 6\n"
    "• Security & Privacy: 4\n"
    "• Compatibility & Usability: 3\n\n"
    "Overall Status: All test cases are currently marked as 'Not Executed' pending live device/backend test run."
)

doc.add_heading("5. Detailed Test Case Tables", level=1)

for tc in test_cases:
    doc.add_heading(f"[{tc['id']}] {tc['scenario']}", level=2)

    table = doc.add_table(rows=8, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    row_data = [
        ("Module", tc["module"]),
        ("Preconditions", tc["preconditions"]),
        ("Test Steps", tc["steps"]),
        ("Test Data", tc["test_data"]),
        ("Expected Result", tc["expected_result"]),
        ("Priority", tc["priority"]),
        ("Test Type", tc["type"]),
        ("Status", tc["status"])
    ]

    for i, (label, val) in enumerate(row_data):
        row = table.rows[i]
        cell_lbl = row.cells[0]
        cell_val = row.cells[1]

        cell_lbl.text = label
        cell_val.text = val

        for paragraph in cell_lbl.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(9.5)
        for paragraph in cell_val.paragraphs:
            for run in paragraph.runs:
                run.font.size = Pt(9.5)

        cell_lbl.width = Inches(1.8)
        cell_val.width = Inches(4.7)

    doc.add_paragraph()

doc.add_heading("6. Known Limitations & Unverified Features", level=1)
doc.add_paragraph(
    "• Production payment gateway live transactions require actual test UPI/cards on sandbox mode.\n"
    "• Live GPS location tracking depends on emulator mock location or physical GPS signal.\n"
    "• Push notifications require Firebase Cloud Messaging (FCM) token registration and active backend push service."
)

doc.save("QuickDrop_Test_Cases.docx")
print("QuickDrop_Test_Cases.docx generated successfully.")
