package com.example.quick_drop.ui;

import android.Manifest;
import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.util.Log;
import android.view.LayoutInflater;
import android.view.View;
import android.view.ViewGroup;
import android.widget.TextView;
import android.widget.Toast;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.core.content.ContextCompat;
import androidx.fragment.app.Fragment;
import androidx.navigation.Navigation;
import com.example.quick_drop.R;
import com.example.quick_drop.utils.ApiClient;
import com.example.quick_drop.utils.UserSession;
import com.google.android.gms.location.FusedLocationProviderClient;
import com.google.android.gms.location.LocationServices;
import com.google.android.material.bottomnavigation.BottomNavigationView;
import com.google.android.material.button.MaterialButton;
import com.google.android.material.materialswitch.MaterialSwitch;
import org.json.JSONArray;
import org.json.JSONObject;

public class PartnerDashboardFragment extends Fragment {

    private View cardActiveDelivery;
    private TextView tvAvailableCount, tvCompletedDeliveries, tvRejectedCount, tvAvailableSummary, tvOnlineStatus;
    private TextView tvOrderID, tvPickupVal, tvDestVal, tvETA;
    private MaterialButton btnViewDelivery;
    private MaterialSwitch switchOnline;
    private FusedLocationProviderClient fusedLocationClient;

    @Nullable
    @Override
    public View onCreateView(@NonNull LayoutInflater inflater, @Nullable ViewGroup container, @Nullable Bundle savedInstanceState) {
        return inflater.inflate(R.layout.fragment_partner_dashboard, container, false);
    }

    @Override
    public void onViewCreated(@NonNull View view, @Nullable Bundle savedInstanceState) {
        super.onViewCreated(view, savedInstanceState);

        fusedLocationClient = LocationServices.getFusedLocationProviderClient(requireActivity());

        TextView tvGreeting = view.findViewById(R.id.tvGreetingPartner);
        if (tvGreeting != null) {
            String name = UserSession.getUserName(requireContext());
            if (name != null && !name.isEmpty()) {
                tvGreeting.setText("Good Morning, " + name.split(" ")[0]);
            } else {
                tvGreeting.setText("Good Morning, Partner");
            }
        }

        tvAvailableCount = view.findViewById(R.id.tvAvailableCount);
        tvCompletedDeliveries = view.findViewById(R.id.tvCompletedDeliveries);
        tvRejectedCount = view.findViewById(R.id.tvRejectedCount);
        tvAvailableSummary = view.findViewById(R.id.tvAvailableSummary);
        cardActiveDelivery = view.findViewById(R.id.cardActiveOrderPartner);
        tvOrderID = view.findViewById(R.id.tvOrderIDPartner);
        tvPickupVal = view.findViewById(R.id.tvPickupPartner);
        tvDestVal = view.findViewById(R.id.tvDestPartner);
        tvETA = view.findViewById(R.id.tvETAPartner);
        btnViewDelivery = view.findViewById(R.id.btnViewDelivery);
        tvOnlineStatus = view.findViewById(R.id.tvOnlineStatus);
        switchOnline = view.findViewById(R.id.switchOnline);

        if (cardActiveDelivery != null) {
            cardActiveDelivery.setVisibility(View.GONE);
        }

        if (switchOnline != null) {
            switchOnline.setOnCheckedChangeListener((buttonView, isChecked) -> {
                // Prevent programmatic setChecked from triggering API calls
                if (!buttonView.isPressed()) return;

                if (tvOnlineStatus != null) {
                    tvOnlineStatus.setText(isChecked ? "You're Online" : "You're Offline");
                }
                String token = UserSession.getToken(requireContext());
                if (!token.isEmpty()) {
                    ApiClient.updatePartnerStatus(token, isChecked, new ApiClient.ApiCallback() {
                        @Override
                        public void onSuccess(JSONObject response) {
                            if (!isAdded()) return;
                            requireActivity().runOnUiThread(() -> {
                                Toast.makeText(getContext(), isChecked ? "You are now ONLINE" : "You are now OFFLINE", Toast.LENGTH_SHORT).show();
                                if (isChecked) fetchAndUpdateGpsLocation(token);
                            });
                        }

                        @Override
                        public void onError(String error) {}
                    });
                }
            });
        }

        loadPartnerDashboard();

        view.findViewById(R.id.btnViewRequests).setOnClickListener(v -> 
            Navigation.findNavController(v).navigate(R.id.action_partnerDashboard_to_availableRequests));

        view.findViewById(R.id.ivPartnerProfile).setOnClickListener(v -> 
            Navigation.findNavController(v).navigate(R.id.action_partnerDashboard_to_profile));

        View cardAddress = view.findViewById(R.id.cardAddressPartner);
        if (cardAddress != null) {
            cardAddress.setOnClickListener(v -> 
                Navigation.findNavController(v).navigate(R.id.action_partnerDashboard_to_partnerMap));
        }

        BottomNavigationView bottomNav = view.findViewById(R.id.bottom_navigation);
        if (bottomNav != null) {
            bottomNav.setSelectedItemId(R.id.partnerDashboardFragment);
            bottomNav.setOnItemSelectedListener(item -> {
                int id = item.getItemId();
                if (id == R.id.availableRequestsFragment) {
                    Navigation.findNavController(view).navigate(R.id.action_partnerDashboard_to_availableRequests);
                    return true;
                } else if (id == R.id.deliveryHistoryPartnerFragment) {
                    Navigation.findNavController(view).navigate(R.id.action_partnerDashboard_to_history);
                    return true;
                } else if (id == R.id.earningsFragment) {
                    Navigation.findNavController(view).navigate(R.id.action_partnerDashboard_to_earnings);
                    return true;
                } else if (id == R.id.partnerProfileFragment) {
                    Navigation.findNavController(view).navigate(R.id.action_partnerDashboard_to_profile);
                    return true;
                }
                return false;
            });
        }
    }

    private void fetchAndUpdateGpsLocation(String token) {
        if (ContextCompat.checkSelfPermission(requireContext(), Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED) {
            try {
                fusedLocationClient.getLastLocation().addOnSuccessListener(requireActivity(), location -> {
                    if (location != null) {
                        double lat = location.getLatitude();
                        double lng = location.getLongitude();
                        Log.d("QuickDrop_Diag", "Partner GPS captured: " + lat + ", " + lng);
                        ApiClient.updatePartnerLocation(token, lat, lng, null);
                    }
                });
            } catch (SecurityException ignored) {}
        }
    }

    @Override
    public void onResume() {
        super.onResume();
        loadPartnerDashboard();
    }

    private void loadPartnerDashboard() {
        String token = UserSession.getToken(requireContext());
        if (token.isEmpty()) return;

        fetchAndUpdateGpsLocation(token);

        ApiClient.getProfile(token, new ApiClient.ApiCallback() {
            @Override
            public void onSuccess(JSONObject response) {
                if (!isAdded()) return;
                requireActivity().runOnUiThread(() -> {
                    boolean isOnline = response.optBoolean("is_online", true);
                    if (switchOnline != null) {
                        switchOnline.setChecked(isOnline);
                    }
                    if (tvOnlineStatus != null) {
                        tvOnlineStatus.setText(isOnline ? "You're Online" : "You're Offline");
                    }
                });
            }

            @Override
            public void onError(String error) {}
        });

        ApiClient.getPartnerActiveDelivery(token, new ApiClient.ApiCallback() {
            @Override
            public void onSuccess(JSONObject response) {
                if (!isAdded()) return;
                requireActivity().runOnUiThread(() -> {
                    JSONObject activeDelivery = response.optJSONObject("active_delivery");
                    if (activeDelivery != null) {
                        bindActiveDeliveryCard(activeDelivery);
                    } else {
                        // Fallback to user dashboard active delivery
                        ApiClient.getDashboard(token, new ApiClient.ApiCallback() {
                            @Override
                            public void onSuccess(JSONObject res2) {
                                if (!isAdded()) return;
                                requireActivity().runOnUiThread(() -> {
                                    JSONObject counts = res2.optJSONObject("counts");
                                    if (counts != null) {
                                        if (tvCompletedDeliveries != null) tvCompletedDeliveries.setText(String.valueOf(counts.optInt("completed", 0)));
                                        if (tvRejectedCount != null) tvRejectedCount.setText(String.valueOf(counts.optInt("cancelled", counts.optInt("rejected", 0))));
                                    }
                                    JSONObject actDel = res2.optJSONObject("active_delivery");
                                    if (actDel != null) {
                                        bindActiveDeliveryCard(actDel);
                                    } else {
                                        if (cardActiveDelivery != null) cardActiveDelivery.setVisibility(View.GONE);
                                    }
                                });
                            }

                            @Override
                            public void onError(String error) {
                                if (cardActiveDelivery != null) cardActiveDelivery.setVisibility(View.GONE);
                            }
                        });
                    }
                });
            }

            @Override
            public void onError(String error) {
                if (!isAdded()) return;
                requireActivity().runOnUiThread(() -> {
                    if (cardActiveDelivery != null) cardActiveDelivery.setVisibility(View.GONE);
                });
            }
        });

        ApiClient.getAvailableRequests(token, new ApiClient.ApiCallback() {
            @Override
            public void onSuccess(JSONObject response) {
                if (!isAdded()) return;
                requireActivity().runOnUiThread(() -> {
                    JSONArray reqs = response.optJSONArray("requests");
                    int count = reqs != null ? reqs.length() : 0;
                    if (tvAvailableCount != null) {
                        tvAvailableCount.setText(String.valueOf(count));
                    }
                    if (tvAvailableSummary != null) {
                        tvAvailableSummary.setText(count + " delivery request" + (count == 1 ? "" : "s") + " available");
                    }
                });
            }

            @Override
            public void onError(String error) {}
        });
    }

    private void bindActiveDeliveryCard(JSONObject activeDelivery) {
        String activeOrderId = activeDelivery.optString("order_id", "");
        boolean pickupVerified = activeDelivery.optBoolean("pickup_verified", false);
        String activeStatus = activeDelivery.optString("status", "ASSIGNED");

        if (cardActiveDelivery != null) {
            cardActiveDelivery.setVisibility(View.VISIBLE);
        }
        if (tvOrderID != null) {
            String oid = activeOrderId;
            if (oid.length() > 6) oid = oid.substring(oid.length() - 6);
            tvOrderID.setText("#" + oid);
        }
        if (tvPickupVal != null) tvPickupVal.setText(activeDelivery.optString("pickup_address", "Pickup Location"));
        if (tvDestVal != null) tvDestVal.setText(activeDelivery.optString("delivery_address", "Destination Location"));
        if (tvETA != null) {
            if ("ARRIVED_PICKUP".equalsIgnoreCase(activeStatus)) {
                tvETA.setText("Arrived at Pickup");
            } else if ("PICKED_UP".equalsIgnoreCase(activeStatus) || "IN_TRANSIT".equalsIgnoreCase(activeStatus)) {
                tvETA.setText("In Transit to Destination");
            } else if (isArrivedAtDestination(activeStatus)) {
                tvETA.setText("Arrived at Destination");
            } else {
                tvETA.setText("Assigned — In Progress");
            }
        }

        View.OnClickListener openOrderListener = v -> {
            if (!activeOrderId.isEmpty()) {
                Bundle args = new Bundle();
                args.putString("order_id", activeOrderId);
                if ("ASSIGNED".equalsIgnoreCase(activeStatus)) {
                    Navigation.findNavController(v).navigate(R.id.destinationDeliveryFragment, args);
                } else if ("ARRIVED_PICKUP".equalsIgnoreCase(activeStatus)) {
                    Navigation.findNavController(v).navigate(R.id.pickupConfirmationFragment, args);
                } else if (pickupVerified || "PICKED_UP".equalsIgnoreCase(activeStatus) || "IN_TRANSIT".equalsIgnoreCase(activeStatus) || isArrivedAtDestination(activeStatus)) {
                    Navigation.findNavController(v).navigate(R.id.proofOfDeliveryFragment, args);
                }
            }
        };

        if (btnViewDelivery != null) btnViewDelivery.setOnClickListener(openOrderListener);
        if (cardActiveDelivery != null) cardActiveDelivery.setOnClickListener(openOrderListener);
    }

    private boolean isArrivedAtDestination(String status) {
        return "ARRIVED_AT_DESTINATION".equalsIgnoreCase(status)
                || "ARRIVED_DESTINATION".equalsIgnoreCase(status);
    }
}
