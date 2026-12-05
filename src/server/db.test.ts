import test from 'node:test';
import assert from 'node:assert/strict';
import { ShowroomDatabase } from './db';
import { hashPassword, verifyPassword } from './auth';
import type { BookingInquiry, OutfitItem } from '../types';

test('scrypt password hashing salts uniquely and verifies with timing-safe comparison', () => {
  const hash1 = hashPassword('Showroom#2026');
  const hash2 = hashPassword('Showroom#2026');

  assert.notEqual(hash1, hash2, 'random salts must produce distinct hashes');
  assert.ok(!hash1.includes('Showroom#2026'), 'hash must never include plaintext password');
  assert.equal(verifyPassword('Showroom#2026', hash1), true);
  assert.equal(verifyPassword('WrongPass#999', hash1), false);
});

test('first registered Login ID becomes Showroom Admin and subsequent IDs become Members', () => {
  const db = new ShowroomDatabase(':memory:');
  try {
    assert.equal(db.hasAnyUsers(), false);

    const owner = db.registerUser({
      loginId: 'Raja_Showroom',
      displayName: 'Raja Silks Owner',
      password: 'OwnerPassword#2026',
    });
    assert.equal(owner.user.loginId, 'raja_showroom');
    assert.equal(owner.user.role, 'admin');
    assert.equal(db.hasAnyUsers(), true);

    const member = db.registerUser({
      loginId: 'meera.sharma',
      displayName: 'Meera Sharma',
      password: 'MemberPassword#2026',
    });
    assert.equal(member.user.loginId, 'meera.sharma');
    assert.equal(member.user.role, 'member');

    // Duplicate login ID (case-insensitive) must be rejected
    assert.throws(
      () =>
        db.registerUser({
          loginId: 'RAJA_SHOWROOM',
          displayName: 'Duplicate Owner',
          password: 'AnotherPassword#2026',
        }),
      /already taken/i,
    );
  } finally {
    db.close();
  }
});

test('login, Bearer token authentication, and server-side session revocation work end to end', () => {
  const db = new ShowroomDatabase(':memory:');
  try {
    db.registerUser({
      loginId: 'jaipur_atelier',
      displayName: 'Jaipur Atelier',
      password: 'CorrectPassword#2026',
    });

    assert.throws(
      () => db.loginUser({ loginId: 'jaipur_atelier', password: 'WrongPassword#2026' }),
      /Invalid Login ID or password/i,
    );

    const signedIn = db.loginUser({
      loginId: 'jaipur_atelier',
      password: 'CorrectPassword#2026',
    });
    const verified = db.authenticateToken(signedIn.token);
    assert.equal(verified?.loginId, 'jaipur_atelier');
    assert.equal(verified?.role, 'admin');

    // Revoking session immediately invalidates the Bearer token
    db.revokeToken(signedIn.token);
    assert.equal(db.authenticateToken(signedIn.token), null);
  } finally {
    db.close();
  }
});

test('last Showroom Admin cannot be demoted, while promoted admins can manage roles', () => {
  const db = new ShowroomDatabase(':memory:');
  try {
    const owner = db.registerUser({
      loginId: 'owner_one',
      displayName: 'Owner One',
      password: 'OwnerPassword#2026',
    });
    const staff = db.registerUser({
      loginId: 'staff_two',
      displayName: 'Staff Two',
      password: 'StaffPassword#2026',
    });

    assert.throws(
      () => db.updateUserRole(owner.user.id, 'member'),
      /At least one Showroom Admin/i,
    );

    const promoted = db.updateUserRole(staff.user.id, 'admin');
    assert.equal(promoted?.role, 'admin');

    const demoted = db.updateUserRole(owner.user.id, 'member');
    assert.equal(demoted?.role, 'member');
  } finally {
    db.close();
  }
});

test('store branding, counter SKUs, and owner-isolated bookings persist reliably in SQLite', () => {
  const db = new ShowroomDatabase(':memory:');
  try {
    const owner = db.registerUser({
      loginId: 'zari_owner',
      displayName: 'Zari Owner',
      password: 'OwnerPassword#2026',
    });
    const shopperA = db.registerUser({
      loginId: 'bride_ananya',
      displayName: 'Ananya',
      password: 'BridePassword#2026',
    });
    const shopperB = db.registerUser({
      loginId: 'groom_rohan',
      displayName: 'Rohan',
      password: 'GroomPassword#2026',
    });

    const savedStore = db.saveStoreConfig({
      storeName: 'Jaipur Zari Palace',
      city: 'Johari Bazaar, Jaipur',
      whatsappNumber: '+91 98290 11223',
      defaultTheme: 'wedding',
      watermarkText: 'Jaipur Zari Palace Bridal Mirror',
      monthlyQuota: 2500,
    });
    assert.equal(savedStore.storeName, 'Jaipur Zari Palace');
    assert.equal(db.getStoreConfig().monthlyQuota, 2500);

    const sku: OutfitItem = {
      id: 'SKU-TEST01',
      title: 'Banarasi Crimson Silk Saree #402',
      designer: 'Varanasi Loom',
      collection: 'Counter Unfolded Sarees & Fabrics',
      garmentType: 'Saree',
      gender: 'Women',
      occasion: 'Wedding',
      shoppingSegment: 'wedding_couture',
      garmentPhotoType: 'folded-saree',
      buyPrice: 18500,
      rentPrice: 3500,
      stitchingPrice: 1800,
      mrp: 22500,
      deposit: 5000,
      fabric: 'Pure Katan Silk',
      embroidery: 'Scanned Live at Showroom Counter',
      includes: ['Showroom Counter Piece'],
      sizes: ['Free Size'],
      rating: 5,
      reviews: 1,
      imageUrl: 'data:image/jpeg;base64,/9j/4AAQSkZJRg==',
      recommendedModelId: 'f4',
      isCustom: true,
    };
    db.insertCustomOutfit(sku, owner.user.id);
    assert.equal(db.listCustomOutfits().length, 1);
    assert.equal(db.deleteCustomOutfit('SKU-TEST01'), true);
    assert.equal(db.listCustomOutfits().length, 0);

    const bookingA: BookingInquiry = {
      id: 'BK-A1',
      outfitId: 'SV-110',
      outfitTitle: 'Royal Kanjeevaram Saree',
      customerName: 'Ananya',
      phone: '9876543210',
      mode: 'rent',
      eventDate: '2026-12-20',
      size: 'Free Size',
      totalAmount: 14500,
      status: 'pending',
      ownerUid: shopperA.user.id,
      createdAt: '2026-12-01T10:00:00.000Z',
    };
    const bookingB: BookingInquiry = {
      id: 'BK-B1',
      outfitId: 'SV-201',
      outfitTitle: 'Ivory Zardosi Sherwani',
      customerName: 'Rohan',
      phone: '9811122233',
      mode: 'buy',
      eventDate: '2026-12-25',
      size: '40',
      totalAmount: 54000,
      status: 'pending',
      ownerUid: shopperB.user.id,
      createdAt: '2026-12-02T10:00:00.000Z',
    };
    db.insertBooking(bookingA);
    db.insertBooking(bookingB);

    // Owner isolation: each member only sees their own booking, while admin sees all
    assert.deepEqual(
      db.listUserBookings(shopperA.user.id).map((b) => b.id),
      ['BK-A1'],
    );
    assert.deepEqual(
      db.listUserBookings(shopperB.user.id).map((b) => b.id),
      ['BK-B1'],
    );
    assert.equal(db.listAllBookings().length, 2);

    const updated = db.updateBookingStatus('BK-A1', 'confirmed');
    assert.equal(updated?.status, 'confirmed');
  } finally {
    db.close();
  }
});

test('Family Vote polls persist options, record relative votes, and reject invalid option IDs', () => {
  const db = new ShowroomDatabase(':memory:');
  try {
    const created = db.createFamilyPoll({
      title: 'Haldi & Reception Shortlist',
      createdByLabel: 'Ananya',
      occasion: 'Wedding',
      storeName: 'ShaadiVastra Studio',
      options: [
        { id: 'opt-1', outfitId: 'SV-110', title: 'Crimson Kanjeevaram', subtitle: 'Nivi drape', imageUrl: '/a.jpg', price: 24500 },
        { id: 'opt-2', outfitId: 'SV-111', title: 'Emerald Banarasi', subtitle: 'Seedha pallu', imageUrl: '/b.jpg', price: 28000 },
      ],
    });
    assert.ok(created.id.startsWith('FV-'));
    assert.equal(created.options.length, 2);
    assert.equal(created.votes.length, 0);

    const afterVote = db.castFamilyPollVote({
      pollId: created.id,
      optionId: created.options[1].id,
      voterName: 'Sunita Bhabhi',
      relation: 'Bhabhi',
      comment: 'Looks regal under mandap lights!',
    });
    assert.equal(afterVote.poll.votes.length, 1);
    assert.equal(afterVote.vote.voterName, 'Sunita Bhabhi');
    assert.equal(afterVote.vote.optionId, created.options[1].id);

    const fetched = db.getFamilyPoll(created.id);
    assert.equal(fetched?.votes.length, 1);

    assert.throws(
      () =>
        db.castFamilyPollVote({
          pollId: created.id,
          optionId: 'opt_999',
          voterName: 'Invalid Voter',
          relation: 'Friend',
          comment: '',
        }),
      /Selected outfit option is invalid/i,
    );
  } finally {
    db.close();
  }
});
