package com.acme.shipments.shipment;

import java.time.Clock;
import java.time.Instant;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import org.springframework.stereotype.Service;

import com.acme.shipments.events.ShipmentEvents;
import com.acme.shipments.shipment.Shipment.Address;
import com.acme.shipments.shipment.Shipment.Carrier;
import com.acme.shipments.shipment.Shipment.Status;

@Service
public class ShipmentService {

    /** Which status can follow which. */
    private static final Map<Status, Set<Status>> NEXT = Map.of(
            Status.PENDING, Set.of(Status.PICKED_UP),
            Status.PICKED_UP, Set.of(Status.IN_TRANSIT),
            Status.IN_TRANSIT, Set.of(Status.DELIVERED, Status.RETURNED),
            Status.DELIVERED, Set.of(),
            Status.RETURNED, Set.of());

    private final Map<UUID, Shipment> shipments = new ConcurrentHashMap<>();
    private final ShipmentEvents events;
    private final Clock clock;

    public ShipmentService(ShipmentEvents events, Clock clock) {
        this.events = events;
        this.clock = clock;
    }

    public Shipment create(String orderId, String customerId, Address address, Carrier carrier) {
        boolean exists = shipments.values().stream().anyMatch(s -> s.orderId().equals(orderId));
        if (exists) {
            throw new ShipmentConflictException("Order " + orderId + " already has a shipment.");
        }
        Instant now = clock.instant();
        UUID id = UUID.randomUUID();
        String tracking = carrier.name().substring(0, 3) + "-" + id.toString().substring(0, 8).toUpperCase();
        Shipment shipment = new Shipment(id, orderId, customerId, address, carrier, Status.PENDING, tracking, now, now);
        shipments.put(id, shipment);
        events.shipmentCreated(shipment);
        return shipment;
    }

    public Optional<Shipment> find(UUID id) {
        return Optional.ofNullable(shipments.get(id));
    }

    public List<Shipment> findByOrder(String orderId) {
        return shipments.values().stream()
                .filter(s -> orderId == null || s.orderId().equals(orderId))
                .sorted(Comparator.comparing(Shipment::createdAt))
                .toList();
    }

    public Shipment changeStatus(UUID id, Status status) {
        Shipment current = find(id).orElseThrow(() -> new ShipmentNotFoundException(id));
        if (!NEXT.get(current.status()).contains(status)) {
            throw new ShipmentConflictException(
                    "A shipment " + current.status() + " cannot become " + status + ".");
        }
        Shipment changed = current.withStatus(status, clock.instant());
        shipments.put(id, changed);
        events.statusChanged(changed, current.status());
        return changed;
    }
}
