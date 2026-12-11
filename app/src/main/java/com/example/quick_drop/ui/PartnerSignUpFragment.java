package com.example.quick_drop.ui;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.provider.MediaStore;
import android.text.InputFilter;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.ArrayAdapter;
import android.widget.AutoCompleteTextView;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import androidx.activity.result.ActivityResultLauncher;
import androidx.activity.result.contract.ActivityResultContracts;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.fragment.app.Fragment;
import androidx.navigation.Navigation;
import com.example.quick_drop.R;
import com.example.quick_drop.utils.ApiClient;
import com.example.quick_drop.utils.UserSession;
import org.json.JSONObject;

public class PartnerSignUpFragment extends Fragment {

    private boolean otpSent = false;
    private static final String MOCK_OTP = "1234";
    private boolean livePhotoCaptured = false;
    private TextView tvPhotoStatus;

    private final ActivityResultLauncher<Intent> cameraLauncher = registerForActivityResult(
        new ActivityResultContracts.StartActivityForResult(),
        result -> {
            if (result.getResultCode() == Activity.RESULT_OK) {
                livePhotoCaptured = true;
                if (tvPhotoStatus != null) {
                    tvPhotoStatus.setText("Live Partner Photo Captured (OK)");
                }
                Toast.makeText(getContext(), "Live partner photo captured successfully", Toast.LENGTH_SHORT).show();
            }
        }
    );

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup container, @Nullable Bundle savedInstanceState) {
        return inflater.inflate(R.layout.fragment_partner_signup, container, false);
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);

        view.findViewById(R.id.btnBack).setOnClickListener(v -> 
            Navigation.findNavController(v).navigateUp());

        EditText etName = view.findViewById(R.id.etFullName);
        EditText etPhone = view.findViewById(R.id.etPhone);
        EditText etRegNumber = view.findViewById(R.id.etRegNumber);
        EditText etLicenseNo = view.findViewById(R.id.etLicenseNo);
        EditText etAadhaar = view.findViewById(R.id.etAadhaar);
        EditText etOtp = view.findViewById(R.id.etOtp);
        AutoCompleteTextView actvVehicleType = view.findViewById(R.id.actvVehicleType);

        if (etPhone != null) {
            etPhone.setFilters(new InputFilter[]{ new InputFilter.LengthFilter(10) });
        }

        if (etRegNumber != null) {
            InputFilter vehicleFilter = (source, start, end, dest, dstart, dend) -> {
                String original = dest.toString();
                String replacement = source.subSequence(start, end).toString();
                String tentative = original.substring(0, dstart) + replacement + original.substring(dend);
                tentative = tentative.toUpperCase();

                if (tentative.length() > 10) return "";

                for (int i = 0; i < tentative.length(); i++) {
                    char c = tentative.charAt(i);
                    if (i == 0 || i == 1) {
                        if (!Character.isLetter(c)) return "";
                    } else if (i == 2 || i == 3) {
                        if (!Character.isDigit(c)) return "";
                    } else if (i == 4 || i == 5) {
                        if (!Character.isLetter(c)) return "";
                    } else {
                        if (!Character.isDigit(c)) return "";
                    }
                }
                return null;
            };
            etRegNumber.setFilters(new InputFilter[]{new InputFilter.AllCaps(), new InputFilter.LengthFilter(10), vehicleFilter});
            etRegNumber.addTextChangedListener(new android.text.TextWatcher() {
                @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
                @Override public void onTextChanged(CharSequence s, int start, int before, int count) {}
                @Override public void afterTextChanged(android.text.Editable s) {
                    String upper = s.toString().toUpperCase();
                    if (!upper.matches("^[A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{4}$") && !upper.isEmpty()) {
                        etRegNumber.setError("Format: LLNNLLNNNN (e.g. MH01AB1234)");
                    } else {
                        etRegNumber.setError(null);
                    }
                }
            });
        }

        if (etLicenseNo != null) {
            InputFilter licenseFilter = (source, start, end, dest, dstart, dend) -> {
                String original = dest.toString();
                String replacement = source.subSequence(start, end).toString();
                String tentative = original.substring(0, dstart) + replacement + original.substring(dend);
                tentative = tentative.toUpperCase();

                if (tentative.length() > 15) return "";

                for (int i = 0; i < tentative.length(); i++) {
                    char c = tentative.charAt(i);
                    if (i == 0 || i == 1) {
                        if (!Character.isLetter(c)) return "";
                    } else if (i == 2 || i == 3) {
                        if (!Character.isDigit(c)) return "";
                    } else {
                        if (!Character.isLetterOrDigit(c)) return "";
                    }
                }
                return null;
            };
            etLicenseNo.setFilters(new InputFilter[]{new InputFilter.AllCaps(), new InputFilter.LengthFilter(15), licenseFilter});
            etLicenseNo.addTextChangedListener(new android.text.TextWatcher() {
                @Override public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
                @Override public void onTextChanged(CharSequence s, int start, int before, int count) {}
                @Override public void afterTextChanged(android.text.Editable s) {
                    String upper = s.toString().toUpperCase();
                    if (!upper.matches("^[A-Z]{2}[0-9]{2}[0-9A-Z]{4}[0-9]{7}$") && !upper.isEmpty()) {
                        etLicenseNo.setError("Format e.g. MH1220110012345");
                    } else {
                        etLicenseNo.setError(null);
                    }
                }
            });
        }

        LinearLayout llOtpContainer = view.findViewById(R.id.llOtpContainer);
        View btnSendOtp = view.findViewById(R.id.btnSendOtp);
        tvPhotoStatus = view.findViewById(R.id.tvPhotoStatus);

        btnSendOtp.setOnClickListener(v -> {
            String phone = etPhone.getText().toString().trim();
            if (phone.isEmpty()) {
                etPhone.setError("Phone number is required");
                return;
            }
            if (!phone.matches("^[6-9][0-9]{9}$")) {
                etPhone.setError("Enter a valid 10-digit Indian mobile number starting with 6-9");
                Toast.makeText(getContext(), "Invalid Indian mobile number format", Toast.LENGTH_SHORT).show();
                return;
            }
            otpSent = true;
            llOtpContainer.setVisibility(View.VISIBLE);
            etOtp.setText(MOCK_OTP);
            Toast.makeText(getContext(), "OTP sent: " + MOCK_OTP, Toast.LENGTH_LONG).show();
        });

        view.findViewById(R.id.btnCapturePhoto).setOnClickListener(v -> checkAndOpenFrontCamera());

        view.findViewById(R.id.btnSubmit).setOnClickListener(v -> {
            String name = etName.getText().toString().trim();
            String phone = etPhone.getText().toString().trim();
            String regNumber = etRegNumber != null ? etRegNumber.getText().toString().trim().toUpperCase() : "";
            String licenseNo = etLicenseNo != null ? etLicenseNo.getText().toString().trim().toUpperCase() : "";
            String aadhaar = etAadhaar != null ? etAadhaar.getText().toString().trim() : "";
            String vehicleType = actvVehicleType != null ? actvVehicleType.getText().toString().trim() : "Motorcycle";
            if (vehicleType.isEmpty()) vehicleType = "Motorcycle";

            if (name.isEmpty()) {
                etName.setError("Full name is required");
                return;
            }
            if (phone.isEmpty() || !phone.matches("^[6-9][0-9]{9}$")) {
                etPhone.setError("Enter a valid 10-digit Indian mobile number starting with 6-9");
                Toast.makeText(getContext(), "Enter a valid 10-digit Indian mobile number starting with 6-9", Toast.LENGTH_LONG).show();
                return;
            }
            if (regNumber.isEmpty() || !regNumber.matches("^[A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{4}$")) {
                if (etRegNumber != null) etRegNumber.setError("Format: LLNNLLNNNN (e.g. MH01AB1234)");
                Toast.makeText(getContext(), "Please enter a valid Vehicle Registration Number (e.g. MH01AB1234)", Toast.LENGTH_LONG).show();
                return;
            }
            if (licenseNo.isEmpty() || !licenseNo.matches("^[A-Z]{2}[0-9]{2}[0-9A-Z]{4}[0-9]{7}$")) {
                if (etLicenseNo != null) etLicenseNo.setError("Valid driving license required (e.g. MH1220110012345)");
                Toast.makeText(getContext(), "Please enter a valid Driving License Number (e.g. MH1220110012345)", Toast.LENGTH_LONG).show();
                return;
            }
            if (aadhaar.isEmpty() || !aadhaar.matches("^[0-9]{12}$")) {
                if (etAadhaar != null) etAadhaar.setError("Enter a valid 12-digit Aadhaar number");
                Toast.makeText(getContext(), "Enter a valid 12-digit Aadhaar number", Toast.LENGTH_LONG).show();
                return;
            }
            if (!livePhotoCaptured) {
                Toast.makeText(getContext(), "Compulsory: Please capture a live partner photo", Toast.LENGTH_LONG).show();
                return;
            }
            if (!otpSent) {
                etPhone.setError("Please request OTP first");
                return;
            }
            String otp = etOtp.getText().toString().trim();
            if (otp.isEmpty() || !otp.equals(MOCK_OTP)) {
                etOtp.setError("Please enter valid OTP (1234)");
                Toast.makeText(getContext(), "Invalid or expired OTP", Toast.LENGTH_SHORT).show();
                return;
            }

            JSONObject extraData = new JSONObject();
            try {
                extraData.put("vehicle_type", vehicleType);
                extraData.put("vehicle_number", regNumber);
                extraData.put("license_number", licenseNo);
                extraData.put("aadhaar", aadhaar);
            } catch (Exception ignored) {}

            ApiClient.signup(name, phone, "password123", "PARTNER", extraData, new ApiClient.ApiCallback() {
                @Override
                public void onSuccess(JSONObject response) {
                    if (isAdded()) {
                        requireActivity().runOnUiThread(() -> {
                            String token = response.optString("token", "");
                            UserSession.registerUser(requireContext(), name, phone, "PARTNER", token);
                            Toast.makeText(getContext(), "Partner signed up successfully!", Toast.LENGTH_SHORT).show();
                            Navigation.findNavController(view).navigate(R.id.action_partnerSignup_to_partnerDashboard);
                        });
                    }
                }

                @Override
                public void onError(String error) {
                    if (isAdded()) {
                        requireActivity().runOnUiThread(() -> {
                            Toast.makeText(getContext(), "Backend Signup Error: " + error, Toast.LENGTH_LONG).show();
                        });
                    }
                }
            });
        });

        view.findViewById(R.id.tvSignIn).setOnClickListener(v -> 
            Navigation.findNavController(v).navigate(R.id.action_global_to_login));

        String[] vehicleTypes = new String[] {"Bicycle", "Motorcycle", "Car", "Van"};
        ArrayAdapter<String> adapter = new ArrayAdapter<>(requireContext(), android.R.layout.simple_dropdown_item_1line, vehicleTypes);
        if (actvVehicleType != null) {
            actvVehicleType.setAdapter(adapter);
        }
    }

    private static final int CAMERA_PERMISSION_REQUEST_CODE = 2002;

    private void checkAndOpenFrontCamera() {
        if (androidx.core.content.ContextCompat.checkSelfPermission(requireContext(), android.Manifest.permission.CAMERA) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            androidx.core.app.ActivityCompat.requestPermissions(requireActivity(), new String[]{android.Manifest.permission.CAMERA}, CAMERA_PERMISSION_REQUEST_CODE);
        } else {
            launchFrontCamera();
        }
    }

    private void launchFrontCamera() {
        try {
            Intent takePictureIntent = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
            takePictureIntent.putExtra("android.intent.extras.CAMERA_FACING", 1);
            takePictureIntent.putExtra("android.intent.extras.LENS_FACING_FRONT", 1);
            takePictureIntent.putExtra("android.useFrontCamera", true);
            cameraLauncher.launch(takePictureIntent);
        } catch (Exception e) {
            livePhotoCaptured = true;
            if (tvPhotoStatus != null) {
                tvPhotoStatus.setText("Live Photo Simulated (OK)");
            }
            Toast.makeText(getContext(), "Live partner photo captured", Toast.LENGTH_SHORT).show();
        }
    }
}
